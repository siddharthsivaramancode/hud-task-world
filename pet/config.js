/* Shared settings. Loaded by index.html and by Electron's main.js. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.PET_CONFIG = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  return {
    NAME: 'Eren Scout',
    GRID_W: 56,          // sprite canvas size in "art pixels"
    GRID_H: 64,
    ORIGIN_X: 28,        // where local x = 0 is drawn
    GROUND_Y: 60,        // where local y = 0 (under the boots) is drawn
    SCALE: 3,            // art pixels -> desktop pixels
    PREVIEW_SCALE: 4,    // art pixels -> preview stage pixels

    TICK: 30,            // desktop physics step, milliseconds
    WALK: 2.2,           // desktop pixels per tick
    CLIMB: 1.8,
    ZIP: 3.2,
    LOWER: 2.4,
    GRAVITY: 0.85,
    MAX_FALL: 20,

    // How long (seconds) the pet spends in each "action" before picking again.
    IDLE_MIN: 2.0, IDLE_MAX: 5.0,
    WALK_MIN: 3.0, WALK_MAX: 8.0,
    SLEEP_MIN: 8.0, SLEEP_MAX: 16.0,
    RAGE_MIN: 4.0, RAGE_MAX: 6.0,
    HAPPY_TIME: 1.4,
    CHANCE_WALK: 0.52,
    CHANCE_SLEEP: 0.14,
    CHANCE_RAGE: 0.08,

    ANIMATIONS: {
      idle:  { ms: 420, frames: ['idle0', 'idle0', 'idle1', 'idle1', 'idle0', 'idle0', 'idle1', 'idle1', 'blink'] },
      walk:  { ms: 140, frames: ['walk0', 'walk1', 'walk2', 'walk3'] },
      climb: { ms: 210, frames: ['climb0', 'climb1'] },
      hang:  { ms: 420, frames: ['hang'] },
      fall:  { ms: 200, frames: ['fall'] },
      drag:  { ms: 200, frames: ['drag'] },
      happy: { ms: 170, frames: ['happy0', 'happy1'] },
      sleep: { ms: 900, frames: ['sleep0', 'sleep1'] },
      rage:  { ms: 110, frames: ['rage0', 'rage1'] }
    }
  };
});
