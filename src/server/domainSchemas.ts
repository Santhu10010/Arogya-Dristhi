import type { DataType, DomainKey, FeatureDefinition } from '../shared/types.js';

export class ModuleSchema {
  public readonly domainKey: DomainKey;
  public readonly features: FeatureDefinition[];
  public readonly schemaVersion: string;
  private readonly featureMap: Map<string, FeatureDefinition>;

  constructor(domainKey: DomainKey, features: FeatureDefinition[], schemaVersion = '1.0') {
    this.domainKey = domainKey;
    this.features = features;
    this.schemaVersion = schemaVersion;
    this.featureMap = new Map(features.map((f) => [f.feature_key, f]));
  }

  getFeature(featureKey: string): FeatureDefinition | undefined {
    return this.featureMap.get(featureKey);
  }

  getFeatureKeys(): string[] {
    return Array.from(this.featureMap.keys());
  }

  getRequiredFeatures(): FeatureDefinition[] {
    return this.features.filter((f) => f.required);
  }

  getSortedFeatures(): FeatureDefinition[] {
    return [...this.features].sort((a, b) => {
      const orderDiff = (a.display_order ?? 0) - (b.display_order ?? 0);
      if (orderDiff !== 0) return orderDiff;
      return a.feature_key.localeCompare(b.feature_key);
    });
  }

  validateValue(featureKey: string, value: unknown): string[] {
    const feature = this.getFeature(featureKey);
    if (!feature) {
      return [`Unknown feature: ${featureKey}`];
    }

    const errors: string[] = [];

    if (feature.required && (value === null || value === undefined || value === '')) {
      errors.push(`${feature.display_label} is required`);
      return errors;
    }

    if (value === null || value === undefined || value === '') {
      return [];
    }

    const dtype: DataType = feature.data_type;

    if (dtype === 'integer') {
      const num = typeof value === 'number' ? value : Number(String(value).trim());
      if (!Number.isFinite(num) || !Number.isInteger(num)) {
        errors.push(`${feature.display_label} must be an integer`);
        return errors;
      }
      if (feature.minimum_value !== null && num < feature.minimum_value) {
        errors.push(`${feature.display_label} must be at least ${feature.minimum_value}`);
      }
      if (feature.maximum_value !== null && num > feature.maximum_value) {
        errors.push(`${feature.display_label} must be at most ${feature.maximum_value}`);
      }
    } else if (dtype === 'number') {
      const num = typeof value === 'number' ? value : Number(String(value).trim());
      if (!Number.isFinite(num)) {
        errors.push(`${feature.display_label} must be a number`);
        return errors;
      }
      if (feature.minimum_value !== null && num < feature.minimum_value) {
        errors.push(`${feature.display_label} must be at least ${feature.minimum_value}`);
      }
      if (feature.maximum_value !== null && num > feature.maximum_value) {
        errors.push(`${feature.display_label} must be at most ${feature.maximum_value}`);
      }
    } else if (dtype === 'category') {
      const allowed = feature.allowed_values ?? [];
      if (allowed.length > 0 && !allowed.includes(value as number | string)) {
        const preview = allowed.slice(0, 5).join(', ');
        const suffix = allowed.length > 5 ? ` (and ${allowed.length - 5} more)` : '';
        errors.push(`${feature.display_label} must be one of: ${preview}${suffix}`);
      }
    } else if (dtype === 'boolean') {
      if (typeof value !== 'boolean') {
        if (typeof value === 'string') {
          if (!['true', 'false', 'yes', 'no', '1', '0'].includes(value.toLowerCase())) {
            errors.push(`${feature.display_label} must be true or false`);
          }
        } else {
          errors.push(`${feature.display_label} must be true or false`);
        }
      }
    }

    return errors;
  }

  validateInputs(inputs: Record<string, unknown>): Record<string, string[]> {
    const errors: Record<string, string[]> = {};

    for (const feature of this.getRequiredFeatures()) {
      const val = inputs[feature.feature_key];
      if (
        !(feature.feature_key in inputs) ||
        val === null ||
        val === undefined ||
        (typeof val === 'string' && val.trim() === '')
      ) {
        errors[feature.feature_key] = [`${feature.display_label} is required`];
      }
    }

    for (const [featureKey, value] of Object.entries(inputs)) {
      const featureErrors = this.validateValue(featureKey, value);
      if (featureErrors.length > 0) {
        errors[featureKey] = featureErrors;
      }
    }

    return errors;
  }
}

export class DiabetesModuleSchema extends ModuleSchema {
  override validateValue(featureKey: string, value: unknown): string[] {
    if (featureKey === 'bmi') {
      if (value !== null && value !== undefined && value !== '') {
        const fVal = Number(value);
        if (Number.isFinite(fVal) && fVal === 0) {
          const feature = this.getFeature(featureKey);
          const label = feature?.display_label ?? featureKey;
          return [
            `${label} cannot be zero (zero indicates missing/invalid value). Please enter a valid measurement or leave blank if unsupported.`,
          ];
        }
      }
    }
    return super.validateValue(featureKey, value);
  }
}

export function createSchemaFromFeatures(
  domainKey: DomainKey,
  features: FeatureDefinition[],
  schemaVersion = '1.0',
): ModuleSchema {
  if (domainKey === 'diabetes') {
    return new DiabetesModuleSchema(domainKey, features, schemaVersion);
  }
  return new ModuleSchema(domainKey, features, schemaVersion);
}
