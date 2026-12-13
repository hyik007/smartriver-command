import test from 'node:test';
import assert from 'node:assert/strict';

import {
  formatGeocodedPlace,
  getLiveBoxCoords,
  SUNGAI_TIRAM_BOX,
} from '../src/lib/riverMap.ts';

test('getLiveBoxCoords prioritizes explicit rbac box_location over devices and default', () => {
  const res = getLiveBoxCoords(
    { 'NODE-01': { lat: 1.6005, lng: 103.8185, name: 'Old Node' } },
    'NODE-01',
    { lat: 1.61234, lon: 103.83456, name: 'New Relocated Bridge' }
  );
  assert.equal(res.lat, 1.61234);
  assert.equal(res.lon, 103.83456);
  assert.equal(res.name, 'New Relocated Bridge');
});

test('getLiveBoxCoords falls back to device node coords and finally SUNGAI_TIRAM_BOX', () => {
  const fromDev = getLiveBoxCoords(
    { 'NODE-01': { lat: 1.6011, lng: 103.8202, name: 'Device Coords' } },
    'NODE-01',
    null
  );
  assert.equal(fromDev.lat, 1.6011);
  assert.equal(fromDev.lon, 103.8202);

  const fallback = getLiveBoxCoords(undefined, 'NODE-01', undefined);
  assert.equal(fallback.lat, SUNGAI_TIRAM_BOX.lat);
  assert.equal(fallback.lon, SUNGAI_TIRAM_BOX.lon);
});

test('formatGeocodedPlace builds crisp riverbank/city label and falls back to coords', () => {
  const fromAddr = formatGeocodedPlace(
    { suburb: 'Pengkalan Rinting', city: 'Johor Bahru', state: 'Johor' },
    undefined,
    1.49245,
    103.70346
  );
  assert.equal(fromAddr, 'Pengkalan Rinting · Johor Bahru');

  const deduped = formatGeocodedPlace(
    { suburb: 'Johor Bahru', city: 'Johor Bahru' },
    undefined,
    1.4612,
    103.7637
  );
  assert.equal(deduped, 'Johor Bahru');

  const fallback = formatGeocodedPlace(undefined, undefined, 1.49245, 103.70346);
  assert.equal(fallback, 'Relocated Site (1.4925, 103.7035)');
});
