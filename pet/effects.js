/*
 * FRAMES, OVERLAYS + EXPORT
 * Poses are tiny parameter sets fed to the drawing functions in art.js.
 * Add a frame here, then reference its name in PET_CONFIG.ANIMATIONS.
 */
(function () {
  const CFG = window.PET_CONFIG;
  const { P, Surface, drawCape, drawCollar, drawGear, drawLeg, drawTorso, drawArms, drawHead, HANG_EXT, HANDLE_LOCAL_Y } = window.PET_ART_PARTS;
  const W = CFG.GRID_W, H = CFG.GRID_H, OX = CFG.ORIGIN_X, GY = CFG.GROUND_Y;

  // ---------------------------------------------------------------- overlays
  function drawShadow(g, rx, lift) {
    const drop = Math.min(2, Math.max(0, Math.round(-(lift || 0) / 2)));
    for (let dx = -rx; dx <= rx; dx++) {
      g.setBase(dx, drop, P.shadow);
      if (Math.abs(dx) <= rx - 3) g.setBase(dx, drop + 1, P.shadow);
      if (Math.abs(dx) <= Math.max(0, rx - 8)) g.setBase(dx, drop + 2, P.shadowSoft);
    }
  }

  const Z_GLYPH = ['#####', '...#.', '..#..', '.#...', '#####'];
  function drawZ(g, x, y, sc, color, shade) {
    for (let pass = 0; pass < 2; pass++) {
      const c = pass === 0 ? shade : color;
      const off = pass === 0 ? 1 : 0;
      for (let r = 0; r < 5; r++) for (let q = 0; q < 5; q++) {
        if (Z_GLYPH[r][q] !== '#') continue;
        g.rect(x + q * sc + off, y + r * sc + off, x + q * sc + sc - 1 + off, y + r * sc + sc - 1 + off, c);
      }
    }
  }

  function drawSparkle(g, cx, cy, big) {
    const arm = big ? 2 : 1;
    for (let i = -arm; i <= arm; i++) {
      g.set(cx + i, cy, i === 0 ? P.boltHi : P.bolt);
      g.set(cx, cy + i, i === 0 ? P.boltHi : P.bolt);
    }
    if (big) for (const [dx, dy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) g.set(cx + dx, cy + dy, P.bolt);
  }

  const PUFF = ['..LL..', '.LLLL.', 'LLLLLs', 'LLLLss', '.Lsss.'];
  function drawPuff(g, x, y) {
    for (let r = 0; r < PUFF.length; r++) for (let c = 0; c < 6; c++) {
      const ch = PUFF[r][c];
      if (ch === 'L') g.set(x + c, y + r, P.steam);
      else if (ch === 's') g.set(x + c, y + r, P.steamSh);
    }
    // detached wisps
    g.set(x + 4, y - 2, P.steam); g.set(x + 5, y - 3, P.steamSh);
    g.set(x - 2, y - 1, P.steamSh);
  }

  const BOLT = ['..yy', '.yy.', '.yy.', 'yy..', 'yy..', '.yy.', '..yy'];
  function drawBolt(g, x, y, flip) {
    for (let r = 0; r < BOLT.length; r++) for (let c = 0; c < 4; c++) {
      const ch = BOLT[r][c];
      if (ch !== 'y') continue;
      const px = flip ? x + 3 - c : x + c;
      g.set(px, y + r, c === 2 && r % 2 === 0 ? P.boltHi : P.bolt);
    }
  }

  function drawEffects(g, pose) {
    g.oy = GY; g.ox = OX;                   // effects stay in frame coordinates
    if (pose.zzz === 1) {
      drawZ(g, 12, -39, 1, P.zzz, P.zzzSh);
      g.set(16, -36, P.zzzSh); g.set(17, -38, P.zzzSh);
    } else if (pose.zzz === 2) {
      drawZ(g, 13, -38, 1, P.zzz, P.zzzSh);
      drawZ(g, 15, -52, 2, P.zzz, P.zzzSh);
    }
    if (pose.sparkle) {
      drawSparkle(g, -17, -42, true);
      drawSparkle(g, 17, -36, false);
      drawSparkle(g, 16, -50, false);
      drawSparkle(g, -18, -28, false);
    }
    if (pose.fx === 'rageA' || pose.fx === 'rageB') {
      if (pose.fx === 'rageA') {
        drawPuff(g, -20, -33);
        drawPuff(g, 15, -25);
        drawBolt(g, -18, -48, false);
        drawBolt(g, 18, -44, true);
        g.set(-13, -38, P.bolt); g.set(-12, -40, P.bolt); g.set(13, -33, P.boltHi);
      } else {
        drawPuff(g, -20, -24);
        drawPuff(g, 15, -37);
        drawBolt(g, -18, -43, true);
        drawBolt(g, 17, -49, false);
        g.set(-12, -31, P.boltHi); g.set(13, -41, P.bolt); g.set(14, -43, P.bolt);
      }
    }
  }

  // ---------------------------------------------------------------- pose list
  const FRAMES = {
    idle0:  { bob: 0, legK: [0, 0], sway: 0, eyes: 'open', mouth: 'neutral', shadow: 12, armOut: 0 },
    idle1:  { bob: -1, legK: [0, 0], sway: 1, eyes: 'open', mouth: 'neutral', shadow: 12, armOut: 0 },
    blink:  { bob: 0, legK: [0, 0], sway: 0, eyes: 'closed', mouth: 'neutral', shadow: 12, armOut: 0 },

    walk0:  { bob: 0, legK: [2, 0], footExtra: [0, 1], sway: -1, armSwing: [1, -1], eyes: 'open', mouth: 'neutral', shadow: 12, armOut: 0 },
    walk1:  { bob: -1, legK: [0, 0], sway: 0, armSwing: [0, 0], eyes: 'open', mouth: 'neutral', shadow: 12, armOut: 0 },
    walk2:  { bob: 0, legK: [0, 2], footExtra: [1, 0], sway: 1, armSwing: [-1, 1], eyes: 'open', mouth: 'neutral', shadow: 12, armOut: 0 },
    walk3:  { bob: -1, legK: [0, 0], sway: 0, armSwing: [0, 0], eyes: 'open', mouth: 'neutral', shadow: 12, armOut: 0 },

    climb0: { bob: 0, legK: [3, 0], footExtra: [0, 1], sway: -1, arms: 'up', armExt: [-2, 3], eyes: 'open', mouth: 'neutral', shadow: 0 },
    climb1: { bob: -1, legK: [0, 3], footExtra: [1, 0], sway: 1, arms: 'up', armExt: [3, -2], eyes: 'open', mouth: 'neutral', shadow: 0 },

    hang:   { bob: 0, legK: [2, 2], legOut: [-1, 1], sway: 1, arms: 'up', armExt: [HANG_EXT, HANG_EXT], handle: true, eyes: 'open', mouth: 'neutral', shadow: 0 },
    fall:   { bob: 0, legK: [3, 3], legOut: [-2, 2], sway: 3, arms: 'up', armExt: [-1, -1], armOut: 1, eyes: 'wide', mouth: 'open', shadow: 0 },
    drag:   { bob: 0, legK: [2, 2], legOut: [-1, 1], sway: 1, arms: 'up', armExt: [-2, -2], eyes: 'wide', mouth: 'open', shadow: 0 },

    happy0: { bob: 0, legK: [0, 0], sway: 1, arms: 'up', armExt: [2, 2], armOut: 0, eyes: 'happy', mouth: 'smile', shadow: 11 },
    happy1: { bob: 0, legK: [1, 1], sway: -1, lift: -3, arms: 'up', armExt: [0, 0], eyes: 'happy', mouth: 'smile', shadow: 8, sparkle: true },

    sleep0: { bob: 0, legK: [0, 0], sway: 0, headDy: 1, headDx: 1, eyes: 'sleep', mouth: 'sleep', shadow: 12, armOut: 0, zzz: 1 },
    sleep1: { bob: 0, legK: [0, 0], sway: 1, headDy: 2, headDx: 1, eyes: 'sleep', mouth: 'sleep', shadow: 12, armOut: 0, zzz: 2 },

    rage0:  { bob: 0, legK: [0, 0], sway: 0, armOut: 1, fist: true, eyes: 'glow', mouth: 'grit', hair: 'rage', shadow: 14, fx: 'rageA' },
    rage1:  { bob: -1, legK: [0, 0], sway: 2, armOut: 1, fist: true, eyes: 'glow', mouth: 'grit', hair: 'rage', shadow: 14, fx: 'rageB' }
  };

  function buildFrame(pose) {
    const g = new Surface();
    const b = pose.bob || 0;
    g.oy = GY + (pose.lift || 0);
    drawCape(g, pose);
    drawGear(g, pose, b);
    if (pose.legs !== 'none') {
      const k = pose.legK || [0, 0], out = pose.legOut || [0, 0], extra = pose.footExtra || [0, 0];
      drawLeg(g, -1, -16 + b, k[0], out[0], extra[0]);
      drawLeg(g, 1, -16 + b, k[1], out[1], extra[1]);
    }
    drawTorso(g, b);
    drawCollar(g, b);
    drawHead(g, pose);
    drawArms(g, pose, b);
    g.outline(P.outline);
    if (pose.shadow) drawShadow(g, pose.shadow, pose.lift || 0);
    drawEffects(g, pose);
    return g.data;
  }

  // ---------------------------------------------------------------- palette -> RGBA
  const colorCache = {};
  function rgba(color) {
    if (colorCache[color]) return colorCache[color];
    let out = [0, 0, 0, 0];
    if (color[0] === '#') {
      if (color.length === 4) out = [parseInt(color[1] + color[1], 16), parseInt(color[2] + color[2], 16), parseInt(color[3] + color[3], 16), 255];
      else out = [parseInt(color.slice(1, 3), 16), parseInt(color.slice(3, 5), 16), parseInt(color.slice(5, 7), 16), 255];
    } else {
      const m = color.match(/rgba?\(([^)]+)\)/);
      if (m) {
        const p = m[1].split(',').map(Number);
        out = [p[0], p[1], p[2], Math.round((p[3] === undefined ? 1 : p[3]) * 255)];
      }
    }
    colorCache[color] = out;
    return out;
  }

  function dataToCanvas(data) {
    const c = document.createElement('canvas');
    c.width = W; c.height = H;
    const ctx = c.getContext('2d');
    const img = ctx.createImageData(W, H);
    for (let i = 0; i < data.length; i++) {
      const color = data[i];
      if (!color) continue;
      const [r, g, b, a] = rgba(color);
      img.data[i * 4] = r; img.data[i * 4 + 1] = g; img.data[i * 4 + 2] = b; img.data[i * 4 + 3] = a;
    }
    ctx.putImageData(img, 0, 0);
    return c;
  }

  const built = {};
  const masks = {};
  for (const name in FRAMES) {
    const data = buildFrame(FRAMES[name]);
    built[name] = dataToCanvas(data);
    const mask = new Uint8Array(W * H);
    for (let i = 0; i < data.length; i++) mask[i] = data[i] ? 1 : 0;
    masks[name] = mask;
  }

  function hitTest(frameName, dir, gx, gy, pad) {
    const mask = masks[frameName];
    if (!mask) return false;
    pad = pad === undefined ? 1 : pad;
    for (let oy = -pad; oy <= pad; oy++) for (let ox = -pad; ox <= pad; ox++) {
      let x = Math.round(gx) + ox;
      const y = Math.round(gy) + oy;
      if (dir < 0) x = W - 1 - x;
      if (x >= 0 && x < W && y >= 0 && y < H && mask[y * W + x]) return true;
    }
    return false;
  }

  // Swatches shown in the template's info panel.
  const SWATCHES = [
    ['Jacket', P.jacket], ['Cloak', P.cape], ['Hair', P.hair], ['Skin', P.skin],
    ['Eyes', P.eye], ['Harness', P.leather], ['Trousers', P.pants], ['Boots', P.boot],
    ['Key', P.key], ['Steam', P.steam], ['Lightning', P.bolt], ['Outline', P.outline]
  ];

  window.PET_ART = {
    frames: built, frameNames: Object.keys(FRAMES), poses: FRAMES, hitTest,
    swatches: SWATCHES, W, H,
    handleGridY: GY + HANDLE_LOCAL_Y,       // cable ends at this art row (top of the overhead bar)
    cableX: OX - 1                          // 2px-wide cable, drawn at cableX and cableX+1
  };
})();
