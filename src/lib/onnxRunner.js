// Runs one crop model in the browser. The photo never leaves the device. Loaded only when a photo is checked.
const SIZE = 224;

/** @returns {Promise<number[]>} raw class scores for one crop */
export async function classifyLeaf(cropId, image) {
  const ort = await import('onnxruntime-web/wasm');
  ort.env.wasm.numThreads = 1; // more threads need cross-origin isolation, which the site does not set
  const name = `${cropId}_head_int8.onnx`;
  const session = await ort.InferenceSession.create(`/models/${name}`, {
    executionProviders: ['wasm'],
    externalData: [{ path: `${name}.data`, data: `/models/${name}.data` }],
  });
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = SIZE;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(image, 0, 0, SIZE, SIZE);
  const { data } = ctx.getImageData(0, 0, SIZE, SIZE);
  const plane = SIZE * SIZE;
  const input = new Float32Array(3 * plane);
  for (let i = 0; i < plane; i += 1) {
    input[i] = (data[i * 4] / 255 - 0.485) / 0.229;
    input[i + plane] = (data[i * 4 + 1] / 255 - 0.456) / 0.224;
    input[i + 2 * plane] = (data[i * 4 + 2] / 255 - 0.406) / 0.225;
  }
  try {
    const out = await session.run({ [session.inputNames[0]]: new ort.Tensor('float32', input, [1, 3, SIZE, SIZE]) });
    return Array.from(out[session.outputNames[0]].data, Number);
  } finally {
    await session.release();
  }
}
