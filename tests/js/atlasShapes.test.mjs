import test from 'node:test';
import assert from 'node:assert/strict';
import { cellColor, resultCells } from '../../src/features/carbon-monitoring/mapShapes.js';
import { LAYER_CONFIG } from '../../src/features/carbon-monitoring/constants/layerConfig.js';

const { ndvi, carbon_heatmap: carbon } = LAYER_CONFIG;
const square = [[22, 89], [22, 90], [23, 90], [23, 89]];

test('a cell has the colour of its step, and a zero is a value', () => {
  assert.equal(cellColor({ ndvi: 0 }, ndvi), ndvi.steps[0].color);
  assert.equal(cellColor({ ndvi: 0.15 }, ndvi), ndvi.steps[1].color);
  assert.equal(cellColor({ ndvi: 0.9 }, ndvi), ndvi.steps.at(-1).color);
  assert.equal(cellColor({ carbon: 130 }, carbon), carbon.steps[3].color);
});

test('a cell without a value has no colour and is counted, never drawn as zero', () => {
  for (const ndviValue of [null, undefined, '', Number.NaN]) assert.equal(cellColor({ ndvi: ndviValue }, ndvi), null);
  const cells = [{ lat: 22.5, lng: 89.5, ndvi: 0.4 }, { lat: 22.6, lng: 89.5 }, { lat: 30, lng: 89.5, ndvi: 0.4 }, { lat: null, lng: 89.5, ndvi: 0.4 }];
  const { shapes, missing, total } = resultCells(square, 'ndvi', { grid_cells: cells });
  assert.deepEqual([shapes.features.length, missing, total], [1, 1, 2]);
  assert.equal(resultCells(square, 'ndvi', null).total, 0);
});
