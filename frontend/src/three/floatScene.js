import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";

// Sign-language themed clay objects floating around the hero headline:
// toy-like 3D hands making hand shapes, a speech bubble that "types", and a
// hand drawn as recognition landmarks. Everything is built from primitives.
//
// Positions are in viewport units (-1..1 of the visible half-width / half-height).

const COLORS = {
  purple: "#8e7de0",
  lilac: "#b6a8f0",
  pink: "#f59fc3",
  cyan: "#6fcce2",
  orange: "#ffad4d",
  cream: "#fff7ee"
};

const geoCache = new Map();
const cached = (key, make) => {
  if (!geoCache.has(key)) geoCache.set(key, make());
  return geoCache.get(key);
};

function clayMaterial(color) {
  return new THREE.MeshPhysicalMaterial({
    color,
    roughness: 0.42,
    metalness: 0,
    clearcoat: 0.45,
    clearcoatRoughness: 0.35,
    sheen: 1,
    sheenColor: new THREE.Color("#ffffff"),
    sheenRoughness: 0.55
  });
}

function sparkleGeometry() {
  const s = new THREE.Shape();
  const k = 0.28;
  s.moveTo(0, 1);
  s.quadraticCurveTo(k, k, 1, 0);
  s.quadraticCurveTo(k, -k, 0, -1);
  s.quadraticCurveTo(-k, -k, -1, 0);
  s.quadraticCurveTo(-k, k, 0, 1);
  const geo = new THREE.ExtrudeGeometry(s, {
    depth: 0.28,
    bevelEnabled: true,
    bevelThickness: 0.14,
    bevelSize: 0.1,
    bevelSegments: 8,
    curveSegments: 24
  });
  geo.center();
  return geo;
}

// ---------------------------------------------------------------------------
// Clay hand. Palm faces the camera (+Z); thumb on the viewer's right (+X).
// pose: { curl: [thumb, index, middle, ring, pinky], spread, thumb: {x, z, curl, pos} }
// ---------------------------------------------------------------------------

const FINGERS = [
  { x: 0.34, len: 0.62, r: 0.118, splay: -0.09 }, // index
  { x: 0.115, len: 0.7, r: 0.122, splay: -0.02 }, // middle
  { x: -0.115, len: 0.64, r: 0.118, splay: 0.05 }, // ring
  { x: -0.34, len: 0.5, r: 0.105, splay: 0.12 } // pinky
];

function capsule(r, len) {
  return cached(`cap-${r}-${len}`, () => new THREE.CapsuleGeometry(r, len, 10, 24));
}

function makeHand(skin, cuffMat, pose) {
  const root = new THREE.Group(); // pivot at the wrist, so the hand can wave
  const hand = new THREE.Group();
  hand.position.y = 0.72;
  root.add(hand);

  const palm = new THREE.Mesh(cached("palm", () => new RoundedBoxGeometry(0.98, 1.0, 0.42, 6, 0.2)), skin);
  hand.add(palm);

  const cuff = new THREE.Mesh(cached("cuff", () => new RoundedBoxGeometry(1.04, 0.34, 0.52, 6, 0.16)), cuffMat);
  cuff.position.y = -0.64;
  hand.add(cuff);

  FINGERS.forEach((f, i) => {
    const curl = pose.curl[i + 1];
    const l1 = f.len * 0.55;
    const l2 = f.len * 0.45;

    const base = new THREE.Group();
    base.position.set(f.x, 0.44, 0);
    base.rotation.set(curl * 1.45, 0, f.splay * (pose.spread ?? 1));
    hand.add(base);

    const seg1 = new THREE.Mesh(capsule(f.r, l1), skin);
    seg1.position.y = l1 / 2;
    base.add(seg1);

    const joint = new THREE.Group();
    joint.position.y = l1;
    joint.rotation.x = curl * 1.55;
    base.add(joint);

    const seg2 = new THREE.Mesh(capsule(f.r * 0.96, l2), skin);
    seg2.position.y = l2 / 2;
    joint.add(seg2);
  });

  // Thumb
  const t = pose.thumb;
  const tBase = new THREE.Group();
  tBase.position.set(...(t.pos || [0.46, -0.12, 0.08]));
  tBase.rotation.set(t.x, 0, t.z);
  hand.add(tBase);
  const t1 = new THREE.Mesh(capsule(0.135, 0.3), skin);
  t1.position.y = 0.15;
  tBase.add(t1);
  const tJoint = new THREE.Group();
  tJoint.position.y = 0.3;
  tJoint.rotation.x = t.curl || 0;
  tBase.add(tJoint);
  const t2 = new THREE.Mesh(capsule(0.125, 0.24), skin);
  t2.position.y = 0.12;
  tJoint.add(t2);

  return root;
}

const POSES = {
  wave: { curl: [0, 0.05, 0.03, 0.05, 0.08], spread: 1.1, thumb: { x: 0.15, z: -0.85, curl: 0.1 } },
  peace: {
    curl: [0, 0, 0, 1, 1],
    spread: 1.6,
    thumb: { x: 1.05, z: 0.55, curl: 0.5, pos: [0.42, -0.02, 0.14] }
  },
  thumbsUp: {
    curl: [0, 1, 1, 1, 1],
    spread: 0,
    // Thumb sticks straight out sideways; the hand is then rolled 90° so it points up.
    thumb: { x: 0, z: -1.5, curl: 0, pos: [0.5, 0.28, 0.1] }
  }
};

// ---------------------------------------------------------------------------
// Speech bubble with "typing" dots
// ---------------------------------------------------------------------------

function makeBubble(mat, dotMat) {
  const g = new THREE.Group();
  const body = new THREE.Mesh(cached("bubble", () => new RoundedBoxGeometry(1.7, 1.12, 0.44, 6, 0.3)), mat);
  g.add(body);
  const tail = new THREE.Mesh(cached("tail", () => new THREE.ConeGeometry(0.24, 0.42, 24)), mat);
  tail.position.set(-0.42, -0.68, 0);
  tail.rotation.z = Math.PI + 0.35;
  g.add(tail);
  const dots = [-0.42, 0, 0.42].map((x) => {
    const d = new THREE.Mesh(cached("dot", () => new THREE.SphereGeometry(0.13, 24, 16)), dotMat);
    d.position.set(x, 0, 0.26);
    g.add(d);
    return d;
  });
  return { group: g, dots };
}

// ---------------------------------------------------------------------------
// Hand drawn as the 21 landmarks the recogniser reads
// ---------------------------------------------------------------------------

const LM_2D = [
  [50, 92], [36, 80], [28, 66], [22, 54], [18, 44],
  [40, 56], [38, 38], [37, 26], [36, 16],
  [50, 54], [50, 34], [50, 22], [50, 10],
  [60, 56], [62, 38], [63, 27], [64, 18],
  [70, 60], [74, 46], [76, 37], [78, 30]
];
const LM_LINES = [
  [0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [5, 6], [6, 7], [7, 8], [5, 9], [9, 10], [10, 11],
  [11, 12], [9, 13], [13, 14], [14, 15], [15, 16], [13, 17], [17, 18], [18, 19], [19, 20], [0, 17]
];

function makeLandmarkHand(pointMat, lineColor) {
  const g = new THREE.Group();
  const pts = LM_2D.map(([x, y], i) => new THREE.Vector3((x - 50) / 42, (55 - y) / 42, Math.sin(i * 1.3) * 0.12));
  pts.forEach((p, i) => {
    const r = i === 0 ? 0.085 : [4, 8, 12, 16, 20].includes(i) ? 0.07 : 0.055;
    const s = new THREE.Mesh(cached(`lm-${r}`, () => new THREE.SphereGeometry(r, 20, 14)), pointMat);
    s.position.copy(p);
    g.add(s);
  });
  const linePos = [];
  LM_LINES.forEach(([a, b]) => linePos.push(...pts[a].toArray(), ...pts[b].toArray()));
  const lineGeo = new THREE.BufferGeometry();
  lineGeo.setAttribute("position", new THREE.Float32BufferAttribute(linePos, 3));
  const lines = new THREE.LineSegments(lineGeo, new THREE.LineBasicMaterial({ color: lineColor, transparent: true, opacity: 0.85 }));
  g.add(lines);
  return g;
}

// ---------------------------------------------------------------------------

export function initFloatScene(container, { reducedMotion = false } = {}) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
  const small = () => container.clientWidth < 700;
  let pixelRatio = Math.min(window.devicePixelRatio, 1.75);
  renderer.setPixelRatio(pixelRatio);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.domElement.setAttribute("aria-hidden", "true");
  renderer.domElement.style.opacity = "0";
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  const env = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environment = env;
  scene.environmentIntensity = 0.8;

  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 60);
  camera.position.set(0, 0, 12);

  scene.add(new THREE.HemisphereLight(0xffffff, 0xd9d2f5, 0.95));
  const key = new THREE.DirectionalLight(0xffffff, 2.2);
  key.position.set(-3, 5, 6);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xc9bdff, 2.2);
  rim.position.set(4, -2, -4);
  scene.add(rim);

  const mats = {
    pink: clayMaterial(COLORS.pink),
    purple: clayMaterial(COLORS.purple),
    orange: clayMaterial(COLORS.orange),
    cyan: clayMaterial(COLORS.cyan),
    cream: clayMaterial(COLORS.cream),
    lilac: clayMaterial(COLORS.lilac),
    point: new THREE.MeshPhysicalMaterial({ color: COLORS.orange, roughness: 0.3, clearcoat: 1, emissive: new THREE.Color(COLORS.orange), emissiveIntensity: 0.25 })
  };
  const sparkleGeo = sparkleGeometry();

  // Each item: object, layout (x, y, size, depth), show on phones?, per-frame animation.
  const items = [];
  // `phone` optionally overrides { x, y, size } on small screens.
  const add = (object, { x, y, size, depth, mobile, phone, animate }) => {
    scene.add(object);
    items.push({ object, x, y, size, depth, mobile, phone, animate, phase: items.length * 1.7 });
  };

  // Waving "hello" hand
  const waveHand = makeHand(mats.pink, mats.cream, POSES.wave);
  add(waveHand, {
    x: -0.72, y: 0.28, size: 0.9, depth: 1, mobile: true, phone: { x: 0.06, y: -0.42, size: 0.9 },
    animate: (o, t) => {
      o.rotation.z = 0.12 + Math.sin(t * 3.2) * 0.32; // wave from the wrist
      o.rotation.y = 0.35 + Math.sin(t * 0.6) * 0.15;
    }
  });

  // Peace sign
  const peaceHand = makeHand(mats.purple, mats.cream, POSES.peace);
  add(peaceHand, {
    x: 0.82, y: 0.32, size: 0.85, depth: 0.85, mobile: false,
    animate: (o, t) => {
      o.rotation.z = -0.18 + Math.sin(t * 0.9) * 0.08;
      o.rotation.y = -0.45 + Math.sin(t * 0.7 + 1) * 0.25;
    }
  });

  // Thumbs up
  const thumbsHand = makeHand(mats.orange, mats.cream, POSES.thumbsUp);
  add(thumbsHand, {
    x: 0.9, y: -0.5, size: 0.62, depth: 0.7, mobile: false,
    animate: (o, t) => {
      // Fist on its side, thumb straight up: a classic thumbs-up.
      o.rotation.z = Math.PI / 2 - 0.08;
      o.rotation.y = -0.35 + Math.sin(t * 0.8 + 2) * 0.22;
    }
  });

  // Speech bubble that "types"
  const bubble = makeBubble(mats.cyan, mats.cream);
  add(bubble.group, {
    x: -0.82, y: -0.5, size: 0.62, depth: 0.8, mobile: false,
    animate: (o, t) => {
      o.rotation.y = 0.4 + Math.sin(t * 0.7) * 0.2;
      o.rotation.z = 0.06;
      bubble.dots.forEach((d, i) => {
        d.position.y = Math.max(0, Math.sin(t * 5 - i * 0.7)) * 0.14;
      });
    }
  });

  // Landmark hand (what the model sees)
  const landmarks = makeLandmarkHand(mats.point, COLORS.lilac);
  add(landmarks, {
    x: -0.6, y: 0.84, size: 0.38, depth: 0.5, mobile: false,
    animate: (o, t) => {
      o.rotation.y = t * 0.5;
    }
  });

  // A couple of sparkles
  const sp1 = new THREE.Mesh(sparkleGeo, mats.lilac);
  add(sp1, { x: 0.55, y: 0.88, size: 0.22, depth: 0.45, mobile: false, animate: (o, t) => { o.rotation.y = t * 0.8; } });
  const sp2 = new THREE.Mesh(sparkleGeo, mats.orange);
  add(sp2, { x: 0.52, y: -0.86, size: 0.18, depth: 0.4, mobile: false, animate: (o, t) => { o.rotation.y = -t * 0.9; } });

  // ---------- Layout ----------
  let halfW = 1;
  let halfH = 1;
  const resize = () => {
    const w = container.clientWidth;
    const h = container.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    halfH = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.position.z;
    halfW = halfH * camera.aspect;
    const isSmall = small();
    items.forEach((it) => {
      it.object.visible = !isSmall || it.mobile;
    });
  };

  // ---------- Input ----------
  const mouse = { x: 0, y: 0, tx: 0, ty: 0 };
  const onPointer = (e) => {
    mouse.tx = (e.clientX / window.innerWidth) * 2 - 1;
    mouse.ty = (e.clientY / window.innerHeight) * 2 - 1;
  };
  if (!reducedMotion) window.addEventListener("pointermove", onPointer, { passive: true });

  let scrollT = 0;
  const onScroll = () => {
    scrollT = Math.min(1.5, window.scrollY / Math.max(1, container.clientHeight));
  };
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // ---------- Loop ----------
  const clock = new THREE.Clock();
  let raf = 0;
  let visible = true;
  let running = true;
  let ready = false;
  const frameTimes = [];

  const frame = () => {
    raf = requestAnimationFrame(frame);
    const dt = Math.min(clock.getDelta(), 0.1);
    const t = reducedMotion ? 0.8 : clock.elapsedTime;
    const intro = reducedMotion ? 1 : Math.min(1, clock.elapsedTime / 1.2);
    const ease = 1 - Math.pow(1 - intro, 3);

    renderer.domElement.style.opacity = String(ease * Math.max(0, 1 - scrollT * 0.9));

    mouse.x += (mouse.tx - mouse.x) * (1 - Math.exp(-dt * 3));
    mouse.y += (mouse.ty - mouse.y) * (1 - Math.exp(-dt * 3));
    const isSmall = small();
    // Desktop: scale with width. Phones: a fixed size that stays clear of the text.
    const scale = isSmall ? 0.5 : Math.min(1.25, Math.max(0.6, halfW / 6));

    items.forEach((it) => {
      if (!it.object.visible) return;
      const floatY = reducedMotion ? 0 : Math.sin(t * 0.9 + it.phase) * 0.16;
      const p = isSmall && it.phone ? { ...it, ...it.phone } : it;
      const px = p.x * halfW * 0.94 - mouse.x * 0.45 * it.depth;
      const py = p.y * halfH * 0.9 + floatY + mouse.y * 0.35 * it.depth + scrollT * 3.2 * it.depth;
      it.object.position.set(px, py, (it.depth - 0.7) * 2);
      it.object.scale.setScalar(p.size * scale * (0.6 + 0.4 * ease));
      it.animate(it.object, t);
    });

    renderer.render(scene, camera);

    frameTimes.push(dt);
    if (frameTimes.length >= 60) {
      const avg = frameTimes.reduce((a, b) => a + b, 0) / frameTimes.length;
      frameTimes.length = 0;
      if (avg > 0.028 && pixelRatio > 1) {
        pixelRatio = Math.max(1, pixelRatio - 0.25);
        renderer.setPixelRatio(pixelRatio);
        resize();
      }
    }

    if (reducedMotion) cancelAnimationFrame(raf); // one still frame is enough
  };

  const start = () => {
    if (!running || !visible || document.hidden) return;
    cancelAnimationFrame(raf);
    clock.getDelta();
    frame();
  };

  const ro = new ResizeObserver(() => {
    resize();
    if (reducedMotion && ready) start(); // re-draw the still frame at the new size
  });
  ro.observe(container);
  resize();

  // Only animate while the hero is on screen.
  const io = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    if (visible) start();
    else cancelAnimationFrame(raf);
  });
  io.observe(container);

  const onVisibility = () => (document.hidden ? cancelAnimationFrame(raf) : start());
  document.addEventListener("visibilitychange", onVisibility);
  ready = true;
  start();

  return {
    dispose() {
      running = false;
      cancelAnimationFrame(raf);
      io.disconnect();
      ro.disconnect();
      window.removeEventListener("pointermove", onPointer);
      window.removeEventListener("scroll", onScroll);
      document.removeEventListener("visibilitychange", onVisibility);
      scene.traverse((o) => {
        if (o.isLineSegments) {
          o.geometry.dispose();
          o.material.dispose();
        }
      });
      geoCache.forEach((g) => g.dispose());
      geoCache.clear();
      sparkleGeo.dispose();
      Object.values(mats).forEach((m) => m.dispose());
      env.dispose();
      pmrem.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    }
  };
}
