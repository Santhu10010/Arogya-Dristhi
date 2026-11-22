import fs from 'node:fs';

interface XptVar {
  name: string;
  type: number; // 1 = numeric, 2 = char
  length: number;
  position: number;
}

function ibmFloatToNumber(buf: Buffer, offset: number, length: number): number | null {
  const bytes = new Uint8Array(8);
  for (let i = 0; i < Math.min(length, 8); i++) {
    bytes[i] = buf[offset + i];
  }

  let restZero = true;
  for (let i = 1; i < 8; i++) {
    if (bytes[i] !== 0) {
      restZero = false;
      break;
    }
  }

  const b0 = bytes[0];
  if (restZero) {
    if (b0 === 0) return 0;
    // Standard SAS missing values: '.', '_', 'A'..'Z'
    if (b0 === 0x2e || b0 === 0x5f || (b0 >= 0x41 && b0 <= 0x5a)) {
      return null;
    }
  }

  const sign = (b0 & 0x80) !== 0 ? -1 : 1;
  const exp16 = (b0 & 0x7f) - 64;

  let mantissa = 0;
  let scale = 1 / 256;
  for (let i = 1; i < 8; i++) {
    mantissa += bytes[i] * scale;
    scale /= 256;
  }

  if (mantissa === 0) return 0;
  return sign * mantissa * Math.pow(16, exp16);
}

export function readXptFile(
  filePath: string,
  wantedColumns?: string[],
): { columns: string[]; rows: Array<Record<string, number | string | null>> } {
  const buf = fs.readFileSync(filePath);
  const wantedSet = wantedColumns ? new Set(wantedColumns.map((c) => c.toUpperCase())) : null;

  let pos = 0;
  const recSize = 80;
  const readRec = (at: number) => buf.subarray(at, at + recSize).toString('ascii');

  // Find NAMESTR HEADER RECORD
  let namestrCount = 0;
  while (pos + recSize <= buf.length) {
    const rec = readRec(pos);
    pos += recSize;
    if (rec.startsWith('HEADER RECORD*******NAMESTR HEADER RECORD')) {
      // Count is at bytes 54..58 (0-indexed)
      namestrCount = parseInt(rec.slice(54, 58).trim(), 10);
      break;
    }
  }

  if (!namestrCount || Number.isNaN(namestrCount)) {
    throw new Error(`Could not find NAMESTR header in ${filePath}`);
  }

  // Each namestr is 140 bytes, padded to 80-byte record boundary
  const namestrSize = 140;
  const vars: XptVar[] = [];
  let cumPos = 0;
  for (let i = 0; i < namestrCount; i++) {
    const off = pos + i * namestrSize;
    const ntype = buf.readInt16BE(off);
    const nlng = buf.readInt16BE(off + 4);
    const nname = buf
      .subarray(off + 8, off + 16)
      .toString('ascii')
      .replace(/\0/g, '')
      .trim()
      .toUpperCase();
    vars.push({ name: nname, type: ntype, length: nlng, position: cumPos });
    cumPos += nlng;
  }

  const totalNamestrBytes = namestrCount * namestrSize;
  const paddedNamestrBytes = Math.ceil(totalNamestrBytes / recSize) * recSize;
  pos += paddedNamestrBytes;

  // Find OBS HEADER RECORD
  while (pos + recSize <= buf.length) {
    const rec = readRec(pos);
    pos += recSize;
    if (rec.startsWith('HEADER RECORD*******OBS     HEADER RECORD')) {
      break;
    }
  }

  const rowLength = vars.reduce((acc, v) => acc + v.length, 0);
  if (rowLength <= 0) {
    throw new Error(`Invalid rowLength in ${filePath}`);
  }

  const selectedVars = wantedSet ? vars.filter((v) => wantedSet.has(v.name)) : vars;
  const rows: Array<Record<string, number | string | null>> = [];

  while (pos + rowLength <= buf.length) {
    // Trailing padding at EOF is ASCII spaces (0x20)
    let allSpaces = true;
    for (let i = 0; i < Math.min(rowLength, 16); i++) {
      if (buf[pos + i] !== 0x20) {
        allSpaces = false;
        break;
      }
    }
    if (allSpaces) {
      let restAllSpaces = true;
      for (let i = 0; i < buf.length - pos; i++) {
        if (buf[pos + i] !== 0x20) {
          restAllSpaces = false;
          break;
        }
      }
      if (restAllSpaces) break;
    }

    const row: Record<string, number | string | null> = {};
    for (const v of selectedVars) {
      const cellOff = pos + v.position;
      if (v.type === 1) {
        row[v.name] = ibmFloatToNumber(buf, cellOff, v.length);
      } else {
        const s = buf.subarray(cellOff, cellOff + v.length).toString('ascii').trim();
        row[v.name] = s || null;
      }
    }
    rows.push(row);
    pos += rowLength;
  }

  return {
    columns: vars.map((v) => v.name),
    rows,
  };
}
