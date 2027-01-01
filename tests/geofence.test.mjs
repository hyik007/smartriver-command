import test from 'node:test';
import assert from 'node:assert/strict';
import {
  GEOFENCE_RADIUS_METERS,
  SUNGAI_TIRAM_BOX,
  SUNGAI_TIRAM_WAREHOUSE,
  evaluateGeofence,
  haversineDistanceMeters,
} from '../src/lib/riverMap.ts';

test('haversineDistanceMeters returns 0 at identical coordinates and accurate meter distances', () => {
  assert.equal(
    haversineDistanceMeters(
      SUNGAI_TIRAM_BOX.lat,
      SUNGAI_TIRAM_BOX.lon,
      SUNGAI_TIRAM_BOX.lat,
      SUNGAI_TIRAM_BOX.lon
    ),
    0
  );

  // ~0.0009 deg latitude is ~100.07 m
  const north100m = haversineDistanceMeters(
    SUNGAI_TIRAM_BOX.lat,
    SUNGAI_TIRAM_BOX.lon,
    SUNGAI_TIRAM_BOX.lat + 0.0009,
    SUNGAI_TIRAM_BOX.lon
  );
  assert.ok(north100m > 99 && north100m < 101, `Expected ~100m, got ${north100m}`);

  // Sungai Tiram Box -> HQ Warehouse should be ~332 m
  const toWarehouse = haversineDistanceMeters(
    SUNGAI_TIRAM_BOX.lat,
    SUNGAI_TIRAM_BOX.lon,
    SUNGAI_TIRAM_WAREHOUSE.lat,
    SUNGAI_TIRAM_WAREHOUSE.lon
  );
  assert.ok(toWarehouse > 300 && toWarehouse < 360, `Expected ~332m, got ${toWarehouse}`);
});

test('evaluateGeofence enforces 100 m on-site radius and fails closed on invalid coordinates', () => {
  assert.equal(GEOFENCE_RADIUS_METERS, 100);

  // 45 m away (typical GPS drift under concrete bridge) -> INSIDE
  const inside = evaluateGeofence(
    SUNGAI_TIRAM_BOX.lat + 0.0004,
    SUNGAI_TIRAM_BOX.lon,
    SUNGAI_TIRAM_BOX.lat,
    SUNGAI_TIRAM_BOX.lon
  );
  assert.equal(inside.withinRadius, true);
  assert.equal(inside.requiresOffsiteReason, false);
  assert.ok(inside.distanceMeters <= 100);

  // At HQ Warehouse (~332 m away) -> OUTSIDE (requires off-site approval reason)
  const outside = evaluateGeofence(
    SUNGAI_TIRAM_WAREHOUSE.lat,
    SUNGAI_TIRAM_WAREHOUSE.lon,
    SUNGAI_TIRAM_BOX.lat,
    SUNGAI_TIRAM_BOX.lon
  );
  assert.equal(outside.withinRadius, false);
  assert.equal(outside.requiresOffsiteReason, true);
  assert.ok(outside.distanceMeters > 300);

  // Invalid / NaN coordinates must fail closed
  const badGps = evaluateGeofence(Number.NaN, SUNGAI_TIRAM_BOX.lon, SUNGAI_TIRAM_BOX.lat, SUNGAI_TIRAM_BOX.lon);
  assert.equal(badGps.withinRadius, false);
  assert.equal(badGps.requiresOffsiteReason, true);
});
