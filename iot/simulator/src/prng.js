/**
 * Deterministic Mulberry32 PRNG and smooth sensor baseline state generator.
 */
export function createSeededRng(seed = 20261228) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function round1(value) {
  return Math.round(value * 10) / 10;
}

/**
 * Generates correlated, gradually changing microclimate readings across time.
 */
export function generateRealisticReadingState(previousState, timestamp, rng) {
  const hour = timestamp.getUTCHours() + timestamp.getUTCMinutes() / 60;
  // Peak solar irradiance & ambient warmth around 14:00 UTC (scaled cleanly)
  const diurnalWave = Math.sin(((hour - 8) / 24) * 2 * Math.PI);
  const daylightFactor = Math.max(0, Math.sin(((hour - 6) / 12) * Math.PI));

  const targetTemp = 27.5 + diurnalWave * 5.5 + (rng() - 0.5) * 0.8;
  const targetHumidity = 68 - diurnalWave * 14 + (rng() - 0.5) * 1.5;
  const targetSoilMoisture = (previousState?.soilMoisture ?? 46.0) + (rng() - 0.52) * 0.6;
  const targetSoilTemp = 24.5 + diurnalWave * 2.2 + (rng() - 0.5) * 0.3;
  const targetLight = daylightFactor * 68000 + rng() * 600;
  const targetLeafWetness =
    targetHumidity > 78 ? 55 + rng() * 25 : 15 + Math.max(0, (70 - diurnalWave * 20) * 0.3);

  const smooth = (prev, target, alpha = 0.35) =>
    prev === undefined ? target : prev * (1 - alpha) + target * alpha;

  return {
    temperature: round1(clamp(smooth(previousState?.temperature, targetTemp), 5, 55)),
    humidity: round1(clamp(smooth(previousState?.humidity, targetHumidity), 10, 99)),
    soilMoisture: round1(clamp(smooth(previousState?.soilMoisture, targetSoilMoisture), 5, 95)),
    soilTemperature: round1(clamp(smooth(previousState?.soilTemperature, targetSoilTemp), 5, 45)),
    lightIntensity: Math.round(clamp(smooth(previousState?.lightIntensity, targetLight, 0.5), 0, 140000)),
    leafWetness: round1(clamp(smooth(previousState?.leafWetness, targetLeafWetness), 0, 100)),
  };
}
