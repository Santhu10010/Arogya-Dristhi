import type { FeatureDefinition, ReportExtractionResponse } from '../shared/types.js';
import { createSchemaFromFeatures } from './domainSchemas.js';
import { getModuleByKey } from './modelRegistry.js';

const MAX_UPLOAD_MB = Number(process.env.HEALTHINTEL_MAX_UPLOAD_MB || '10');
const MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024;

/**
 * Check for duplicate object keys at any nesting level in raw JSON text
 * before calling JSON.parse (which silently keeps the last duplicate key).
 */
function hasDuplicateJsonKeys(raw: string): boolean {
  let i = 0;
  const len = raw.length;

  function skipWhitespace() {
    while (i < len && /\s/.test(raw[i])) i++;
  }

  function parseString(): string {
    i++; // skip opening quote
    let out = '';
    while (i < len) {
      const ch = raw[i];
      if (ch === '\\') {
        out += raw.slice(i, i + 2);
        i += 2;
      } else if (ch === '"') {
        i++;
        return out;
      } else {
        out += ch;
        i++;
      }
    }
    throw new Error('Unterminated string');
  }

  function parseValue(): boolean {
    skipWhitespace();
    if (i >= len) throw new Error('Unexpected end');
    const ch = raw[i];
    if (ch === '{') {
      i++;
      skipWhitespace();
      const keys = new Set<string>();
      if (raw[i] === '}') {
        i++;
        return false;
      }
      while (i < len) {
        skipWhitespace();
        if (raw[i] !== '"') throw new Error('Expected key');
        const key = parseString();
        if (keys.has(key)) return true;
        keys.add(key);
        skipWhitespace();
        if (raw[i] !== ':') throw new Error('Expected colon');
        i++;
        if (parseValue()) return true;
        skipWhitespace();
        if (raw[i] === ',') {
          i++;
        } else if (raw[i] === '}') {
          i++;
          return false;
        } else {
          throw new Error('Expected comma or brace');
        }
      }
      throw new Error('Unterminated object');
    } else if (ch === '[') {
      i++;
      skipWhitespace();
      if (raw[i] === ']') {
        i++;
        return false;
      }
      while (i < len) {
        if (parseValue()) return true;
        skipWhitespace();
        if (raw[i] === ',') {
          i++;
        } else if (raw[i] === ']') {
          i++;
          return false;
        } else {
          throw new Error('Expected comma or bracket');
        }
      }
      throw new Error('Unterminated array');
    } else if (ch === '"') {
      parseString();
      return false;
    } else {
      // number, true, false, null
      while (i < len && !/[\s,\]\}]/.test(raw[i])) i++;
      return false;
    }
  }

  return parseValue();
}

function parseCsvLine(line: string): string[] {
  const cells: string[] = [];
  let current = '';
  let inQuotes = false;

  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        current += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === ',' && !inQuotes) {
      cells.push(current);
      current = '';
    } else {
      current += ch;
    }
  }
  cells.push(current);
  return cells;
}

function validateAndConvert(
  featKey: string,
  val: unknown,
  featureDef: FeatureDefinition,
): { success: boolean; value: number | string | null; error?: string } {
  if (typeof val === 'number') {
    if (!Number.isFinite(val)) {
      return { success: false, value: null, error: 'Non-finite numeric value (NaN/Infinity) is not allowed.' };
    }
  } else if (typeof val === 'string') {
    const vLower = val.trim().toLowerCase();
    if (['nan', 'inf', '-inf', 'infinity', '-infinity'].includes(vLower)) {
      return { success: false, value: null, error: 'Non-finite numeric value (NaN/Infinity) is not allowed.' };
    }
  }

  const dtype = featureDef.data_type;
  if (dtype === 'integer') {
    if (typeof val === 'number') {
      if (!Number.isInteger(val)) {
        return { success: false, value: null, error: `Decimal value supplied for integer feature '${featKey}'.` };
      }
      return { success: true, value: val };
    }
    if (typeof val === 'string') {
      const trimmed = val.trim();
      if (trimmed === '') {
        return { success: false, value: null, error: `Could not parse value for feature '${featKey}'.` };
      }
      const f = Number(trimmed);
      if (!Number.isFinite(f)) {
        return { success: false, value: null, error: `Could not parse value for feature '${featKey}'.` };
      }
      if (!Number.isInteger(f)) {
        return { success: false, value: null, error: `Decimal value supplied for integer feature '${featKey}'.` };
      }
      return { success: true, value: f };
    }
    return { success: false, value: null, error: `Could not parse value for feature '${featKey}'.` };
  }

  if (dtype === 'number') {
    if (typeof val === 'number') {
      return { success: true, value: val };
    }
    if (typeof val === 'string') {
      const trimmed = val.trim();
      if (trimmed === '') {
        return { success: false, value: null, error: `Could not parse value for feature '${featKey}'.` };
      }
      const f = Number(trimmed);
      if (!Number.isFinite(f)) {
        return { success: false, value: null, error: `Could not parse value for feature '${featKey}'.` };
      }
      return { success: true, value: f };
    }
    return { success: false, value: null, error: `Could not parse value for feature '${featKey}'.` };
  }

  if (dtype === 'category') {
    if (typeof val === 'number') {
      if (!Number.isFinite(val)) {
        return { success: false, value: null, error: 'Non-finite numeric value.' };
      }
      return { success: true, value: val };
    }
    if (typeof val === 'string') {
      const trimmed = val.trim();
      if (/^-?\d+$/.test(trimmed)) {
        return { success: true, value: parseInt(trimmed, 10) };
      }
      if (/^-?\d+\.\d+$/.test(trimmed)) {
        const f = Number(trimmed);
        if (Number.isFinite(f)) {
          return { success: true, value: Number.isInteger(f) ? Math.trunc(f) : f };
        }
      }
      return { success: true, value: trimmed };
    }
    return { success: true, value: String(val) };
  }

  return { success: true, value: String(val) };
}

export function parseUploadedReport(
  rawContent: string,
  fileName: string,
  domainKey: string,
): ReportExtractionResponse {
  if (domainKey !== 'cardiovascular' && domainKey !== 'diabetes' && domainKey !== 'lifestyle') {
    throw new Error(`Unknown or unsupported domain key: ${domainKey}`);
  }

  if (!rawContent || rawContent.length === 0) {
    return { candidates: {}, errors: ['Uploaded file is empty.'] };
  }

  const byteSize = Buffer.byteLength(rawContent, 'utf-8');
  if (byteSize > MAX_UPLOAD_BYTES) {
    return {
      candidates: {},
      errors: [`Uploaded file exceeds maximum allowed size of ${MAX_UPLOAD_MB} MB.`],
    };
  }

  const fileLower = fileName.toLowerCase();
  if (!fileLower.endsWith('.csv') && !fileLower.endsWith('.json')) {
    return {
      candidates: {},
      errors: ['Unsupported file format. Please upload a structured CSV or JSON report.'],
    };
  }

  const mod = getModuleByKey(domainKey);
  if (!mod) {
    throw new Error(`Module not found: ${domainKey}`);
  }

  const schema = createSchemaFromFeatures(domainKey, mod.features, mod.schema_version);
  const validKeys = new Set(schema.getFeatureKeys());
  const candidates: Record<string, number | string> = {};
  const errors: string[] = [];

  try {
    if (fileLower.endsWith('.json')) {
      let duplicateDetected = false;
      try {
        duplicateDetected = hasDuplicateJsonKeys(rawContent);
      } catch {
        return { candidates: {}, errors: ['Invalid JSON structure or duplicate keys detected.'] };
      }
      if (duplicateDetected) {
        return { candidates: {}, errors: ['Invalid JSON structure or duplicate keys detected.'] };
      }

      let data: unknown;
      try {
        data = JSON.parse(rawContent);
      } catch {
        return { candidates: {}, errors: ['Invalid JSON structure or duplicate keys detected.'] };
      }

      if (!data || typeof data !== 'object' || Array.isArray(data)) {
        return { candidates: {}, errors: ['Invalid JSON structure. Expected dictionary object.'] };
      }

      const obj = data as Record<string, unknown>;
      const extraTopKeys = Object.keys(obj).filter((k) => k !== 'features');
      if (extraTopKeys.length > 0) {
        return {
          candidates: {},
          errors: ["Invalid JSON structure. Extra top-level keys detected. Expected only 'features'."],
        };
      }

      const featuresObj = obj.features;
      if (!featuresObj || typeof featuresObj !== 'object' || Array.isArray(featuresObj)) {
        return {
          candidates: {},
          errors: ["Invalid JSON structure. Expected exact supported format with 'features' root object."],
        };
      }

      for (const [k, v] of Object.entries(featuresObj as Record<string, unknown>)) {
        if (!validKeys.has(k)) {
          errors.push(`Unknown feature key '${k}' in report.`);
          continue;
        }
        const featDef = schema.getFeature(k);
        if (featDef) {
          const converted = validateAndConvert(k, v, featDef);
          if (converted.success && converted.value !== null) {
            const schemaErrs = schema.validateValue(k, converted.value);
            if (schemaErrs.length > 0) {
              errors.push(...schemaErrs);
            } else {
              candidates[k] = converted.value;
            }
          } else {
            errors.push(converted.error || `Could not parse value for feature '${k}'.`);
          }
        }
      }
    } else {
      // CSV parsing
      const lines = rawContent.replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n');
      // Remove trailing empty line if file ends with newline
      while (lines.length > 0 && lines[lines.length - 1] === '') {
        lines.pop();
      }
      if (lines.length === 0) {
        return { candidates: {}, errors: ['CSV file is empty or missing data rows.'] };
      }

      const header = parseCsvLine(lines[0]).map((c) => c.trim());
      if (header.length !== 2 || header[0] !== 'feature_key' || header[1] !== 'value') {
        return {
          candidates: {},
          errors: [
            'Unsupported CSV structure. Expected exact columns: feature_key,value in exact order with no extra columns.',
          ],
        };
      }

      const seenKeys = new Set<string>();
      let rowCount = 0;

      for (let idx = 1; idx < lines.length; idx++) {
        const line = lines[idx];
        rowCount++;
        const cells = parseCsvLine(line);
        if (cells.length !== 2) {
          return {
            candidates: {},
            errors: ['Malformed CSV row: expected exactly 2 cells (feature_key, value).'],
          };
        }

        const featKey = cells[0].trim();
        const valStr = cells[1].trim();
        if (!featKey || !valStr) {
          return {
            candidates: {},
            errors: ['Malformed CSV row: missing feature key or value.'],
          };
        }

        if (seenKeys.has(featKey)) {
          errors.push(`Duplicate feature key '${featKey}' in report.`);
          continue;
        }
        seenKeys.add(featKey);

        if (!validKeys.has(featKey)) {
          errors.push(`Unknown feature key '${featKey}' in report.`);
          continue;
        }

        const featDef = schema.getFeature(featKey);
        if (featDef) {
          const converted = validateAndConvert(featKey, valStr, featDef);
          if (converted.success && converted.value !== null) {
            const schemaErrs = schema.validateValue(featKey, converted.value);
            if (schemaErrs.length > 0) {
              errors.push(...schemaErrs);
            } else {
              candidates[featKey] = converted.value;
            }
          } else {
            errors.push(converted.error || `Could not parse value for feature '${featKey}'.`);
          }
        }
      }

      if (rowCount === 0) {
        return { candidates: {}, errors: ['CSV file is empty or missing data rows.'] };
      }
    }
  } catch {
    return { candidates: {}, errors: ['Error parsing report due to malformed input.'] };
  }

  if (errors.length > 0) {
    return { candidates: {}, errors };
  }

  return { candidates, errors: [] };
}
