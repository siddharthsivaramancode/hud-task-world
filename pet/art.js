/*
 * PIXEL ART ENGINE + SPRITE DATA
 * Everything here is drawn from code, one blocky pixel at a time.
 * Local coordinates: x = 0 is the middle of the pet, y = 0 is the ground
 * line under the boots (so the head lives at negative y).
 * Edit the palette first, then the draw functions, then the FRAMES poses.
 */
(function () {
  const CFG = window.PET_CONFIG;
  const W = CFG.GRID_W, H = CFG.GRID_H;

  const P = {
    outline: '#1b1217',
    // Eren's hair: warm chestnut brown, not black.
    hair: '#4b2c1b', hairHi: '#805332', hairDk: '#2e1a0f', hairDk2: '#1f1109',
    brow: '#2a180d',
    skin: '#f2c6a0', skinHi: '#ffe3c5', skinSh: '#d19870', skinNose: '#d89d76',
    // Survey Corps teal-green eyes.
    eyeWhite: '#fff8ee', eye: '#30cbac', eyeDk: '#16786d', eyeGlint: '#d8fff6',
    eyeGlow: '#95ffe9', eyeHot: '#ffe36a', eyeWhiteHot: '#f2fffb',
    mouth: '#7c4034', mouthDk: '#4f2522', teeth: '#fff8ee', blush: '#e9957f',
    jacket: '#b27b45', jacketHi: '#d9a76b', jacketSh: '#885e34', jacketDk: '#5e3f22',
    shirt: '#f4ecdc', shirtSh: '#cfc4b0',
    pants: '#efe7d6', pantsSh: '#c5bba6', pantsHi: '#fbf6ea',
    leather: '#4a2d20', leatherHi: '#7c5039', leatherDk: '#2f1c13',
    metal: '#a9b4ba', metalHi: '#eef4f6', metalDk: '#657179',
    cape: '#4f6e42', capeHi: '#78995f', capeDk: '#344a2c', capeDk2: '#243520',
    boot: '#5c3b29', bootHi: '#84573a', bootDk: '#382217',
    key: '#e8b93c', keyHi: '#fff0a8', keyDk: '#9d7420', chain: '#b5a37c',
    crestBlue: '#3b7ac6', crestBlueDk: '#28548f', crestWhite: '#f4f8fc',
    shadow: 'rgba(16,12,24,0.34)', shadowSoft: 'rgba(16,12,24,0.18)',
    zzz: '#d9f5f0', zzzSh: '#3b6f69',
    steam: '#e9f7f3', steamSh: '#a9cfc9',
    bolt: '#ffe36a', boltHi: '#fffbd6'
  };

  // ---------------------------------------------------------------- surface
  class Surface {
    constructor() {
      this.data = new Array(W * H).fill(null);
      this.ox = CFG.ORIGIN_X;
      this.oy = CFG.GROUND_Y;
    }
    index(lx, ly) {
      const x = this.ox + lx, y = this.oy + ly;
      return (x < 0 || x >= W || y < 0 || y >= H) ? -1 : y * W + x;
    }
    set(lx, ly, color) {
      const i = this.index(lx, ly);
      if (i >= 0) this.data[i] = color || null;
    }
    get(lx, ly) {
      const i = this.index(lx, ly);
      return i >= 0 ? this.data[i] : null;
    }
    setBase(lx, ly, color) {
      // Ignores the current lift offset. Used for the ground shadow.
      const x = CFG.ORIGIN_X + lx, y = CFG.GROUND_Y + ly;
      if (x >= 0 && x < W && y >= 0 && y < H) this.data[y * W + x] = color;
    }
    rect(x0, y0, x1, y1, color) {
      const xa = Math.min(x0, x1), xb = Math.max(x0, x1);
      const ya = Math.min(y0, y1), yb = Math.max(y0, y1);
      for (let y = ya; y <= yb; y++) for (let x = xa; x <= xb; x++) this.set(x, y, color);
    }
    hline(x0, x1, y, color) { this.rect(x0, y, x1, y, color); }
    vline(x, y0, y1, color) { this.rect(x, y0, x, y1, color); }
    outline(color) {
      const add = [];
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
        if (this.data[y * W + x]) continue;
        const n = [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dy]) => {
          const nx = x + dx, ny = y + dy;
          return nx >= 0 && nx < W && ny >= 0 && ny < H && this.data[ny * W + nx];
        });
        if (n) add.push(y * W + x);
      }
      for (const i of add) this.data[i] = color;
    }
  }

  // ---------------------------------------------------------------- hair maps
  // One entry per column, from local x = -13 to x = +13.
  // TOP  = highest hair row, LINE = lowest row of the front hair curtain.
  // The curtain parts in the middle (high LINE around x = 0) and sweeps down
  // into chin-length side locks at x = +-9..+-12: the classic Eren cut.
  const HAIR_X0 = -13;
  // Smooth, slightly layered chestnut mop with a clear middle part.
  const HAIR_TOP = [
    -37, -41, -44, -46, -48, -49, -50, -51, -51, -52, -52, -52, -52, -52, -52, -52, -52, -52, -51, -51, -50, -49, -48, -46, -44, -41, -37
  ];
  // The curtain parts in the middle (high values around x = 0) and sweeps down
  // to frame the temples, then falls into jaw-length side locks: Eren's cut.
  const HAIR_LINE = [
    -34, -33, -33, -34, -36, -39, -42, -44, -45, -45, -45, -46, -46, -46, -46, -46, -45, -45, -45, -44, -42, -39, -36, -34, -33, -33, -34
  ];
  // Two chunky off-centre tufts keep the top from looking like a smooth helmet.
  const HAIR_TUFTS = [[-8, -50], [-7, -52], [-6, -52], [-5, -53], [-4, -51], [-1, -53], [0, -53], [1, -53], [4, -51], [5, -52], [6, -52], [7, -50]];
  // Extra spikes for the raging / Titan-spark frames: [x, highest y]. Gaps between
  // spikes keep the normal silhouette, so it reads as wild hair, not a cone.
  const RAGE_SPIKES = [[-10, -50], [-9, -54], [-7, -55], [-6, -54], [-5, -58], [-4, -55], [-2, -56], [-1, -58], [2, -58], [3, -55], [4, -57], [5, -54], [7, -55], [8, -52], [9, -53], [10, -50], [11, -48]];

  function hairAt(g, x, y) { return g.get(x, y) === P.hair; }
  function hi(g, x, y) { if (hairAt(g, x, y)) g.set(x, y, P.hairHi); }
  function sh(g, x, y) { if (hairAt(g, x, y)) g.set(x, y, P.hairDk); }

  // ---------------------------------------------------------------- cape / collar
  function drawCape(g, pose) {
    const b = pose.bob || 0, sway = pose.sway || 0;
    const flare = pose.hair === 'rage' ? 1 : 0;
    for (let i = 0; i <= 18; i++) {
      const y = -26 + b + i, t = i / 18;
      const shift = Math.round(sway * t);
      const xL = -13 - Math.round(t * (3 + flare)) + shift;
      const xR = 13 + Math.round(t * (3 + flare)) + shift;
      for (let x = xL; x <= xR; x++) {
        let c = P.cape;
        const fold = ((x - shift + 128) % 6);
        if (x <= xL + 1) c = P.capeHi;
        else if (x >= xR - 1) c = P.capeDk;
        else if (i > 5 && (fold === 2 || fold === 3) && i < 15) c = P.capeDk;
        if (i >= 17) c = P.capeDk;
        g.set(x, y, c);
      }
    }
    // tattered lower edge, kept out of the centre gap so the legs read clearly
    for (let x = -17; x <= 17; x++) {
      const sx = x - sway;
      if (Math.abs(sx) < 3) continue;
      const m = ((sx + 64) % 5);
      if (m === 0 || m === 1 || m === 4) g.set(x, -7 + b, P.capeDk);
      if (m === 1 && ((sx + 80) % 2 === 0)) g.set(x, -6 + b, P.capeDk2);
    }
  }

  function drawCollar(g, b) {
    // Green cloak collar bunched over the shoulders.
    for (let x = -11; x <= -4; x++) {
      g.set(x, -25 + b, x <= -9 ? P.capeDk : P.cape);
      if (x >= -10 && x <= -5) g.set(x, -26 + b, x <= -7 ? P.capeHi : P.cape);
    }
    for (let x = 4; x <= 11; x++) {
      g.set(x, -25 + b, x >= 9 ? P.capeDk : P.cape);
      if (x >= 5 && x <= 10) g.set(x, -26 + b, x >= 8 ? P.capeDk : (x <= 6 ? P.capeHi : P.cape));
    }
    g.set(-11, -24 + b, P.capeDk); g.set(11, -24 + b, P.capeDk);
  }

  // ---------------------------------------------------------------- ODM gear boxes
  function drawGear(g, pose, b) {
    const dy = Math.round((b || 0) / 2);
    for (const s of [-1, 1]) {
      const xo = s < 0 ? -18 : 15;
      // metal blade box hanging at the hip, half hidden behind the arm
      g.rect(xo, -14 + dy, xo + 3, -8 + dy, P.metal);
      g.hline(xo, xo + 3, -14 + dy, P.metalHi);
      g.hline(xo, xo + 3, -8 + dy, P.metalDk);
      g.vline(s < 0 ? xo + 3 : xo, -13 + dy, -9 + dy, P.metalDk);
      g.set(xo + (s < 0 ? 0 : 3), -13 + dy, P.metalHi);
      // vents + a brass clasp
      g.set(xo + 1, -11 + dy, P.metalDk); g.set(xo + 2, -11 + dy, P.metalDk);
      g.set(xo + 1, -10 + dy, P.metalDk);
      g.set(xo + (s < 0 ? 1 : 2), -12 + dy, P.key);
      // mounting strap back to the belt
      g.set(s * 13, -15 + dy, P.leather); g.set(s * 13, -14 + dy, P.leatherHi);
    }
  }

  // ---------------------------------------------------------------- legs / boots
  function drawLeg(g, side, topY, k, outShift, footExtra) {
    const s = side, sh = outShift || 0;
    const r = (a, b, y0, y1, c) => g.rect(Math.min(a, b) + sh, y0, Math.max(a, b) + sh, y1, c);
    const p = (a, b, c) => g.set(a + sh, b, c);
    const outerPants = 8 * s, inner = 2 * s;
    const cuffOuter = 10 * s, shaftOuter = 9 * s, shaftInner = 2 * s;
    const footOuter = (11 + (footExtra || 0)) * s;

    // slim white trousers tucked into the boots: bright outer edge, fold line,
    // shaded inner edge against the gap, and a shadow row above the boot cuff
    r(outerPants, inner, topY, -8 - k, P.pants);
    g.vline(outerPants + sh, topY, -9 - k, P.pantsHi);
    g.vline(inner + sh, topY, -8 - k, P.pantsSh);
    g.set(inner - s + sh, -9 - k, P.pantsSh);
    g.set(outerPants - s + sh, topY + 1, P.pantsSh);
    g.set(outerPants - s + sh, topY + 2, P.pantsSh);
    g.set(outerPants - s + sh, topY + 3, P.pantsSh);
    r(outerPants, inner, -9 - k, -9 - k, P.pantsSh);

    // thigh harness strap + buckle
    const sy = Math.max(topY, -10);
    r(outerPants, inner, sy, sy, P.leather);
    p(outerPants, sy, P.leatherHi);
    p(outerPants - s, sy, P.leatherHi);
    const bx = outerPants - 1 * s;
    r(outerPants, bx, sy, sy + 1, P.metal);
    p(outerPants, sy, P.metalHi);
    p(bx, sy + 1, P.metalDk);

    // tall brown boot: folded cuff, shaft, foot
    r(cuffOuter, inner, -8 - k, -7 - k, P.boot);
    p(cuffOuter, -8 - k, P.bootHi); p(cuffOuter + s, -8 - k, P.bootHi);
    p(cuffOuter, -7 - k, P.bootHi);
    p(inner, -7 - k, P.bootDk);

    const topShaft = -6 - k, botShaft = -3 - k;
    r(shaftOuter, shaftInner, topShaft, botShaft, P.boot);
    g.vline(shaftOuter + sh, topShaft, botShaft - 1, P.bootHi);
    g.vline(shaftOuter + s + sh, topShaft, topShaft + 1, P.bootHi);
    g.vline(shaftInner + sh, topShaft, botShaft, P.bootDk);
    g.set(shaftOuter - s + sh, topShaft + 2, P.bootDk);

    r(footOuter, shaftInner, -2 - k, -1 - k, P.boot);
    g.hline(Math.min(footOuter, shaftInner) + sh, Math.max(footOuter, shaftInner) + sh, -1 - k, P.bootDk);
    p(footOuter, -2 - k, P.bootHi);
    p(footOuter - s, -2 - k, P.bootHi);
    p(footOuter, -1 - k, P.bootDk);
  }

  // ---------------------------------------------------------------- torso
  // 7-wide winged crest (Wings of Freedom) on the wearer's right chest.
  const CREST = [
    'w.....w',
    'ww.b.ww',
    '.wwbww.',
    '..wbw..',
    '...b...'
  ];
  function drawCrest(g, x0, y0, b) {
    const cw = CREST[0].length;
    for (let r = 0; r < CREST.length; r++) for (let c = 0; c < cw; c++) {
      const ch = CREST[r][c];
      if (ch === 'w') g.set(x0 + c, y0 + r + b, r === CREST.length - 1 && c > 1 && c < cw - 2 ? P.crestBlueDk : P.crestWhite);
      else if (ch === 'b') g.set(x0 + c, y0 + r + b, r === CREST.length - 1 ? P.crestBlueDk : P.crestBlue);
    }
  }

  function buckle(g, cx, cy) {
    g.rect(cx - 1, cy, cx + 1, cy + 1, P.metal);
    g.set(cx - 1, cy, P.metalHi);
    g.set(cx + 1, cy + 1, P.metalDk);
  }

  function drawTorso(g, b) {
    const Y = y => y + b;
    // Cropped Survey Corps jacket + rounded shoulders.
    g.rect(-11, Y(-25), 11, Y(-19), P.jacket);
    g.rect(-10, Y(-26), 10, Y(-26), P.jacket);
    // shading: light from the upper left, hem dark along the bottom edge
    g.vline(-11, Y(-25), Y(-20), P.jacketHi);
    g.hline(-10, -6, Y(-26), P.jacketHi);
    g.vline(11, Y(-25), Y(-19), P.jacketSh);
    g.vline(10, Y(-25), Y(-19), P.jacketSh);
    g.hline(-11, 11, Y(-19), P.jacketDk);
    g.set(-11, Y(-26), P.jacketHi); g.set(-10, Y(-26), P.jacketHi);
    g.set(9, Y(-26), P.jacket); g.set(10, Y(-26), P.jacketSh);

    // open white shirt: wide collar, then a neat strip above the belt
    g.rect(-3, Y(-25), 3, Y(-23), P.shirt);
    g.rect(-3, Y(-22), 3, Y(-20), P.shirtSh);
    g.rect(-2, Y(-22), 2, Y(-20), P.shirt);
    g.vline(2, Y(-22), Y(-20), P.shirtSh);
    g.set(-2, Y(-21), P.shirtSh);
    g.set(-3, Y(-25), P.shirtSh); g.set(3, Y(-25), P.shirtSh);
    // jacket edge against the shirt
    g.vline(-3, Y(-22), Y(-20), P.jacketDk);
    g.vline(3, Y(-22), Y(-20), P.jacketDk);

    // jacket lapel fold on the plain side
    g.set(6, Y(-25), P.jacketHi); g.set(6, Y(-24), P.jacketHi); g.set(7, Y(-25), P.jacket);
    g.set(7, Y(-20), P.jacketDk); g.set(8, Y(-21), P.jacketDk);

    // winged crest on the left of the picture
    drawCrest(g, -10, -24, b);

    // ODM harness: shoulder straps over the shirt + wide belt
    for (const y of [-25, -24, -23, -22, -21, -20]) {
      g.set(-3, Y(y), P.leatherHi); g.set(3, Y(y), P.leather); g.set(4, Y(y), P.leatherHi);
    }
    g.rect(-11, Y(-18), 11, Y(-17), P.leather);
    g.hline(-11, -3, Y(-18), P.leatherHi);
    g.hline(-11, 11, Y(-17), P.leatherDk);

    // silver hardware on the belt
    buckle(g, 0, Y(-18));
    for (const x of [-9, 9]) { g.set(x, Y(-18), P.metalHi); g.set(x, Y(-17), P.metalDk); }
    g.set(-8, Y(-18), P.metal); g.set(8, Y(-18), P.metal);

    // neck
    g.rect(-2, Y(-29), 2, Y(-26), P.skin);
    g.vline(2, Y(-29), Y(-27), P.skinSh);
    g.hline(-1, 1, Y(-28), P.skinSh);

    // the golden key around his neck — Eren's most personal keepsake
    g.set(-3, Y(-26), P.chain); g.set(3, Y(-26), P.chain);
    g.set(-2, Y(-25), P.chain); g.set(2, Y(-25), P.chain);
    g.set(-1, Y(-24), P.chain); g.set(1, Y(-24), P.chain);
    g.set(0, Y(-23), P.key);
    g.rect(-1, Y(-22), 1, Y(-22), P.key); g.set(0, Y(-22), P.shirt);
    g.set(-1, Y(-21), P.keyDk); g.set(1, Y(-21), P.keyDk);
    g.set(0, Y(-21), P.keyHi); g.set(0, Y(-20), P.key);
    g.set(0, Y(-19), P.key); g.set(1, Y(-19), P.key); g.set(2, Y(-19), P.keyDk);
    g.set(1, Y(-20), P.keyDk); g.set(0, Y(-18), P.keyDk);
  }

  // ---------------------------------------------------------------- arms
  function drawArmDown(g, side, b, dy, dx, outward, fist) {
    const s = side;
    const ox = (dx || 0) + s * (outward || 0), oy = (dy || 0);
    const xa = 12 * s, xb = 15 * s, lo = Math.min(xa, xb), hi = Math.max(xa, xb);
    const yTop = -24 + b + oy, yBot = -17 + b + oy;
    g.rect(lo + ox, yTop, hi + ox, yBot, P.jacket);
    g.set(11 * s + ox, yTop + 1, P.jacket);
    g.set(11 * s + ox, yTop + 2, P.jacketSh);
    const hiCol = s < 0 ? hi + ox : lo + ox;
    const shCol = s < 0 ? lo + ox : hi + ox;
    g.vline(hiCol, yTop, yBot - 1, P.jacketHi);
    g.vline(shCol, yTop + 1, yBot, P.jacketSh);
    g.hline(lo + ox, hi + ox, yBot, P.jacketDk);
    g.set(s < 0 ? lo + ox : hi + ox, yTop, P.jacketSh);

    const hy = yBot + 1;
    g.rect(lo + ox, hy, hi + ox, hy + 2, P.skin);
    g.hline(lo + ox, hi + ox, hy + 2, P.skinSh);
    g.set(hiCol, hy, P.skinHi);
    if (fist) { g.set(lo + ox, hy + 1, P.skinSh); g.set(hi + ox, hy + 1, P.skinSh); g.set(hiCol, hy, P.skin); }
  }

  const UP_TOP = -49;               // top of a raised hand before armExt is added

  function drawArmUp(g, side, b, ext, outward) {
    const s = side, ox = s * (outward || 0);
    const xa = 12 * s, xb = 15 * s, lo = Math.min(xa, xb), hi = Math.max(xa, xb);
    const handTop = UP_TOP + b + ext;
    const yCuff = handTop - 1;
    g.rect(lo + ox, -25 + b, hi + ox, yCuff, P.jacket);
    g.set(11 * s + ox, -24 + b, P.jacket);
    g.set(11 * s + ox, -23 + b, P.jacketSh);
    g.vline(lo + ox, -25 + b, yCuff - 1, P.jacketHi);   // light comes from the left
    g.vline(hi + ox, -25 + b, yCuff, P.jacketSh);
    g.hline(lo + ox, hi + ox, yCuff, P.jacketDk);

    // hand: a mitten-shaped fist one pixel wider than the sleeve on the outside
    const hLo = lo + ox + (s < 0 ? -1 : 0), hHi = hi + ox + (s < 0 ? 0 : 1);
    g.set(hLo + 2, handTop, P.skin); g.set(hLo + 3, handTop, P.skin);
    g.rect(hLo, handTop + 1, hHi, handTop + 2, P.skin);
    g.hline(hLo, hHi, handTop + 3, P.skinSh);
    g.set(hLo, handTop + 1, P.skinHi); g.set(hLo + 1, handTop + 1, P.skinHi);
    g.set(hLo, handTop + 2, P.skinSh);
  }

  const HANG_EXT = -2;
  const HANDLE_LOCAL_Y = UP_TOP + HANG_EXT - 1;   // -52: overhead bar the pet hangs from

  function drawArms(g, pose, b) {
    if (pose.arms === 'up') {
      if (pose.handle) {
        g.hline(-17, 17, HANDLE_LOCAL_Y + b, P.metalDk);
        g.hline(-17, 17, HANDLE_LOCAL_Y + 1 + b, P.metal);
        g.hline(-12, 12, HANDLE_LOCAL_Y + 1 + b, P.metalHi);
        g.set(-17, HANDLE_LOCAL_Y + 1 + b, P.metalDk); g.set(17, HANDLE_LOCAL_Y + 1 + b, P.metalDk);
      }
      const ext = pose.armExt || [0, 0];
      const out = pose.armOut || 0;
      drawArmUp(g, -1, b, ext[0], out);
      drawArmUp(g, 1, b, ext[1], out);
    } else {
      const sw = pose.armSwing || [0, 0];
      const dx = pose.armDx || [0, 0];
      const out = pose.armOut || 0;
      drawArmDown(g, -1, b, sw[0], dx[0], out, pose.fist);
      drawArmDown(g, 1, b, sw[1], dx[1], out, pose.fist);
    }
  }

  // ---------------------------------------------------------------- head
  // Brows are drawn before the front hair so the bangs tuck over their outer ends.
  function drawBrows(g, pose, X, Y) {
    const style = pose.brows || (pose.eyes === 'glow' ? 'rage' : pose.eyes === 'happy' ? 'happy' : pose.eyes === 'wide' ? 'raised' : 'firm');
    // Determined brows angle down toward the bridge of the nose (inner ends lower).
    const sets = {
      firm:   { L: [[-7, -42], [-6, -42], [-5, -42], [-4, -42], [-3, -42], [-2, -42], [-3, -41], [-2, -41]], R: [[7, -42], [6, -42], [5, -42], [4, -42], [3, -42], [2, -42], [3, -41], [2, -41]] },
      rage:   { L: [[-7, -43], [-6, -43], [-5, -42], [-4, -42], [-3, -41], [-2, -41], [-3, -42], [-2, -42]], R: [[7, -43], [6, -43], [5, -42], [4, -42], [3, -41], [2, -41], [3, -42], [2, -42]] },
      raised: { L: [[-7, -44], [-6, -44], [-5, -44], [-4, -44], [-3, -43], [-2, -43]], R: [[7, -44], [6, -44], [5, -44], [4, -44], [3, -43], [2, -43]] },
      happy:  { L: [[-7, -42], [-6, -43], [-5, -43], [-4, -43], [-3, -42], [-2, -42]], R: [[7, -42], [6, -43], [5, -43], [4, -43], [3, -42], [2, -42]] },
      calm:   { L: [[-7, -42], [-6, -42], [-5, -42], [-4, -42], [-3, -42], [-2, -42]], R: [[7, -42], [6, -42], [5, -42], [4, -42], [3, -42], [2, -42]] }
    };
    const s = sets[style] || sets.firm;
    for (const [x, y] of s.L.concat(s.R)) g.set(X(x), Y(y), P.brow);
  }

  // 6 wide x 4 tall eyes. Col 0 is the OUTER corner (mirrored for the right eye).
  // Rounded anime eyes: dark upper lash, white corners, large teal iris, soft
  // lower lid (no heavy box), and a bright glint. This is what makes him read
  // as Eren rather than a generic scout.
  const EYES = {
    open: [
      '.LLLL.',
      'wTTTTw',
      'wTgTDw',
      '.sDDs.'
    ],
    glow: [
      '.LLLL.',
      'WGGGGW',
      'WGhGGW',
      '.sGGs.'
    ]
  };
  function drawOneEye(g, outerX, dir, X, Y, style) {
    const col = c => outerX + dir * c;
    const top = -39;
    if (style === 'closed') {           // blink: gentle downward lid
      for (const [c, y] of [[0, -37], [1, -38], [2, -38], [3, -38], [4, -38], [5, -37]]) g.set(X(col(c)), Y(y), P.outline);
      return;
    }
    if (style === 'sleep') {
      for (const [c, y] of [[0, -37], [1, -37], [2, -37], [3, -37], [4, -37], [5, -37]]) g.set(X(col(c)), Y(y), P.outline);
      g.set(X(col(1)), Y(-36), P.skinSh);
      return;
    }
    if (style === 'happy') {            // smiling arc ^
      for (const [c, y] of [[0, -36], [1, -37], [2, -38], [3, -38], [4, -37], [5, -36]]) g.set(X(col(c)), Y(y), P.outline);
      return;
    }
    const map = style === 'glow'
      ? { L: P.outline, W: P.eyeWhiteHot, G: P.eyeGlow, h: P.eyeWhiteHot, s: P.skinSh }
      : { L: P.outline, w: P.eyeWhite, T: P.eye, g: P.eyeGlint, D: P.eyeDk, s: P.skinSh };
    const rows = EYES[style === 'glow' ? 'glow' : 'open'];
    for (let r = 0; r < rows.length; r++) {
      for (let c = 0; c < 6; c++) {
        const ch = rows[r][c];
        if (ch !== '.') g.set(X(col(c)), Y(top + r), map[ch]);
      }
    }
  }

  function drawEyes(g, pose, X, Y) {
    const style = pose.eyes || 'open';
    drawOneEye(g, -7, 1, X, Y, style);
    drawOneEye(g, 7, -1, X, Y, style);
  }

  function drawMouth(g, style, X, Y) {
    if (style === 'smile') {
      g.set(X(-2), Y(-31), P.mouth); g.set(X(-1), Y(-31), P.teeth); g.set(X(0), Y(-31), P.teeth); g.set(X(1), Y(-31), P.teeth); g.set(X(2), Y(-31), P.mouth);
      g.set(X(-1), Y(-30), P.mouth); g.set(X(0), Y(-30), P.mouthDk); g.set(X(1), Y(-30), P.mouth);
      return;
    }
    if (style === 'grit') {
      for (let x = -2; x <= 2; x++) g.set(X(x), Y(-31), P.mouthDk);
      g.set(X(-2), Y(-30), P.teeth); g.set(X(-1), Y(-30), P.mouthDk); g.set(X(0), Y(-30), P.teeth); g.set(X(1), Y(-30), P.mouthDk); g.set(X(2), Y(-30), P.teeth);
      g.set(X(-3), Y(-31), P.mouth); g.set(X(3), Y(-31), P.mouth);
      return;
    }
    if (style === 'open') {
      g.rect(X(-1), Y(-31), X(1), Y(-30), P.mouthDk);
      g.set(X(0), Y(-31), P.mouth);
      return;
    }
    if (style === 'sleep') {
      g.set(X(-1), Y(-31), P.mouth); g.set(X(0), Y(-31), P.mouth);
      return;
    }
    // default: a firm little line with a hint of lower lip
    g.set(X(-1), Y(-31), P.mouth); g.set(X(0), Y(-31), P.mouth); g.set(X(1), Y(-31), P.mouth);
    g.set(X(0), Y(-30), P.skinSh);
  }

  function drawHead(g, pose) {
    const b = pose.bob || 0;
    const hx = pose.headDx || 0, hy = b + (pose.headDy || 0);
    const X = x => x + hx, Y = y => y + hy;

    // 1. back hair: darker mass behind the face, falling to the nape
    for (let x = -12; x <= 12; x++) {
      const i = x - HAIR_X0;
      const top = HAIR_TOP[i] + 2;
      const ax = Math.abs(x);
      const bottom = ax >= 10 ? (-28 - ((ax + (x < 0 ? 1 : 0)) % 2)) : -29;
      for (let y = top; y <= bottom; y++) g.set(X(x), Y(y), P.hairDk);
    }
    // tiny out-flicks at the ends of the side locks
    g.set(X(-14), Y(-31), P.hair); g.set(X(-14), Y(-30), P.hairDk);
    g.set(X(14), Y(-31), P.hair); g.set(X(14), Y(-30), P.hairDk);

    // 2. face: open at the eyes, soft cheeks, gently pointed chin, shaded on the right
    const faceRows = [
      [-47, 5], [-46, 6], [-45, 7], [-44, 8], [-43, 8], [-42, 8], [-41, 8], [-40, 8], [-39, 8], [-38, 8],
      [-37, 8], [-36, 8], [-35, 7], [-34, 7], [-33, 6], [-32, 6], [-31, 5], [-30, 4], [-29, 3], [-28, 2], [-27, 1]
    ];
    for (const [y, w] of faceRows) {
      for (let x = -w; x <= w; x++) {
        let c = P.skin;
        if (x >= w - 1 && y >= -38) c = P.skinSh;        // shaded right cheek / temple
        if (x >= 3 && x <= 5 && y === -35) c = P.skinSh; // plane under the right eye
        if (y === -27) c = P.skinSh;                     // chin underside
        if (x >= -7 && x <= -6 && y >= -45 && y <= -44) c = P.skinHi; // forehead light
        g.set(X(x), Y(y), c);
      }
    }
    g.set(X(-6), Y(-31), P.skinSh); g.set(X(-5), Y(-30), P.skinSh); // left jaw hint

    // 3. brows + eyes, nose, mouth
    drawBrows(g, pose, X, Y);
    drawEyes(g, pose, X, Y);
    g.set(X(0), Y(-33), P.skinNose); g.set(X(1), Y(-33), P.skinSh); g.set(X(0), Y(-32), P.skinSh);
    drawMouth(g, pose.mouth, X, Y);
    if (pose.mouth === 'smile') for (const [x, y] of [[-6, -33], [-6, -32], [6, -33], [6, -32]]) g.set(X(x), Y(y), P.blush);

    // 4. front hair curtain: parted in the middle, sweeping to the side locks
    for (let i = 0; i < HAIR_TOP.length; i++) {
      const x = HAIR_X0 + i;
      for (let y = HAIR_TOP[i]; y <= HAIR_LINE[i]; y++) g.set(X(x), Y(y), P.hair);
    }
    for (const [x, y] of HAIR_TUFTS) g.set(X(x), Y(y), P.hair);
    // stray bang tips framing the temples
    for (const [x, y] of [[-8, -41], [-8, -40], [-7, -41], [-6, -43], [-6, -42], [6, -43], [6, -42], [7, -41], [8, -41], [8, -40]]) g.set(X(x), Y(y), P.hair);

    // 5. highlights (light from the upper left) and darker strand shadows
    const H = [
      // crown shine along the upper-left curve
      [-9, -46], [-8, -47], [-7, -48], [-6, -49], [-5, -50], [-4, -51], [-3, -51], [-2, -51],
      [-9, -45], [-8, -46], [-7, -47], [-6, -48], [-5, -49], [-4, -50], [-3, -50], [-2, -50],
      // right-hand sheen, a little lower
      [5, -50], [6, -49], [7, -48], [8, -47], [9, -45], [10, -43], [6, -48], [7, -47], [8, -46], [9, -44],
      // streaks following the parted bangs down the left side
      [-2, -48], [-3, -48], [-4, -47], [-4, -46], [-4, -45], [-5, -47], [-5, -46], [-5, -45], [-6, -45], [-6, -44],
      [-6, -43], [-7, -42], [-7, -41], [-8, -41], [-8, -40], [-9, -39], [-9, -38], [-10, -37], [-11, -36], [-11, -35], [-12, -34], [-12, -33],
      // ... and the right side
      [2, -48], [3, -48], [4, -47], [4, -46], [4, -45], [5, -47], [5, -46], [5, -45], [6, -45], [6, -44],
      [6, -43], [7, -42], [7, -41], [8, -41], [8, -40], [9, -39], [9, -38], [10, -37], [11, -36], [11, -35], [12, -34], [12, -33],
      [-12, -36], [-12, -35], [12, -36], [12, -35]
    ];
    for (const [x, y] of H) hi(g, X(x), Y(y));
    const S = [
      [0, -52], [0, -51], [0, -50], [0, -49], [-1, -48], [1, -48], [-2, -49], [1, -49],
      [2, -46], [3, -45], [4, -44], [5, -43], [6, -42], [7, -41], [8, -38], [9, -37], [10, -35], [11, -33], [12, -31],
      [-9, -42], [-9, -41], [-10, -39], [-10, -38], [-11, -34], [-11, -32], [11, -34], [11, -32]
    ];
    for (const [x, y] of S) sh(g, X(x), Y(y));
    // darker crease on the left of the part, bright ridge on the right
    g.set(X(2), Y(-51), P.hairHi); g.set(X(2), Y(-50), P.hairHi); g.set(X(2), Y(-49), P.hairHi); g.set(X(2), Y(-48), P.hairHi);
    g.set(X(-2), Y(-51), P.hairDk); g.set(X(-2), Y(-50), P.hairDk); g.set(X(-2), Y(-49), P.hairDk); g.set(X(-1), Y(-47), P.hairDk);

    // 6. rage / Titan-spark extras: wild spikes, teal shifter marks under the eyes
    if (pose.hair === 'rage') {
      for (const [x, yTop] of RAGE_SPIKES) {
        const i = Math.max(0, Math.min(HAIR_TOP.length - 1, x - HAIR_X0));
        for (let y = yTop; y <= HAIR_TOP[i] + 1; y++) g.set(X(x), Y(y), P.hair);
        g.set(X(x), Y(yTop), P.hairHi); g.set(X(x), Y(yTop + 1), P.hairHi);
        if (x + 1 <= 13) g.set(X(x + 1), Y(yTop + 2), P.hairHi);
      }
      for (const [x, y, c] of [[-6, -34, 'eyeGlow'], [-6, -33, 'eye'], [6, -34, 'eyeGlow'], [6, -33, 'eye']]) g.set(X(x), Y(y), P[c]);
    }
  }

  // expose palette + helpers for effects.js
  window.PET_ART_PARTS = { P, Surface, drawCape, drawCollar, drawGear, drawLeg, drawTorso, drawArms, drawHead, HANG_EXT, HANDLE_LOCAL_Y };
})();
