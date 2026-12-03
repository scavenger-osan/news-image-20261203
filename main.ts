import { copyFileSync, mkdirSync, openSync, readSync, fstatSync, closeSync } from 'node:fs';
import { join } from 'node:path';

const OUTPUT_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
const SOURCE_IMAGE = new URL('./entry.png', import.meta.url);
const TARGET_IMAGE = join(OUTPUT_DIR, 'entry.png');

mkdirSync(OUTPUT_DIR, { recursive: true });
copyFileSync(SOURCE_IMAGE, TARGET_IMAGE);

const warnings = validatePngOrJpeg(SOURCE_IMAGE, {
  maxBytes: 1048576,
  maxWidth: 1024,
  maxHeight: 1024,
});
for (const line of warnings) {
  console.error(line);
}

function validatePngOrJpeg(
  fileUrl: URL,
  limits: { maxBytes: number; maxWidth: number; maxHeight: number },
): string[] {
  const fd = openSync(fileUrl, 'r');
  let byteLength = 0;
  let header: Buffer;
  try {
    byteLength = fstatSync(fd).size;
    const cap = Math.min(byteLength, 4 * 1024 * 1024);
    header = Buffer.alloc(cap);
    const bytesRead = readSync(fd, header, 0, cap, 0);
    header = header.subarray(0, bytesRead);
  } finally {
    closeSync(fd);
  }

  const dims = readImageDimensions(header);
  const errors: string[] = [];
  if (byteLength > limits.maxBytes) {
    errors.push(`size ${byteLength} exceeds max ${limits.maxBytes} bytes`);
  }
  if (!dims) {
    errors.push('entry.png is not a valid PNG or JPEG header');
  } else if (dims.width > limits.maxWidth || dims.height > limits.maxHeight) {
    errors.push(`dimensions ${dims.width}x${dims.height} exceed ${limits.maxWidth}x${limits.maxHeight}`);
  }
  return errors;
}

function readImageDimensions(buf: Uint8Array): { width: number; height: number } | null {
  const isPng =
    buf.length >= 24 &&
    buf[0] === 0x89 &&
    buf[1] === 0x50 &&
    buf[2] === 0x4e &&
    buf[3] === 0x47 &&
    buf[12] === 0x49 &&
    buf[13] === 0x48 &&
    buf[14] === 0x44 &&
    buf[15] === 0x52;
  if (isPng) {
    const width = ((buf[16]! << 24) | (buf[17]! << 16) | (buf[18]! << 8) | buf[19]!) >>> 0;
    const height = ((buf[20]! << 24) | (buf[21]! << 16) | (buf[22]! << 8) | buf[23]!) >>> 0;
    return { width, height };
  }
  if (buf.length >= 3 && buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) {
    let offset = 2;
    while (offset + 9 <= buf.length && buf[offset] === 0xff) {
      const marker = buf[offset + 1]!;
      if (marker === 0xff) {
        offset += 1;
      } else if (marker === 0x01 || (marker >= 0xd0 && marker <= 0xd8)) {
        offset += 2;
      } else if (marker >= 0xc0 && marker <= 0xcf && marker !== 0xc4 && marker !== 0xc8 && marker !== 0xcc) {
        const height = (buf[offset + 5]! << 8) | buf[offset + 6]!;
        const width = (buf[offset + 7]! << 8) | buf[offset + 8]!;
        return { width, height };
      } else if (marker === 0xd9 || marker === 0xda) {
        return null;
      } else {
        offset += 2 + ((buf[offset + 2]! << 8) | buf[offset + 3]!);
      }
    }
  }
  return null;
}
