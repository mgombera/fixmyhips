"use client";

import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Environment, Lightformer, OrbitControls, useGLTF } from "@react-three/drei";
import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import L from "./landmarks.json";
import { ADD_MAX, FLEX_MAX, IR_MAX, poseAt } from "./parts";
import type { PartId, ViewId, Stage } from "./parts";
import { ANCHOR as G_ANCHOR, BARE, FOOTPRINTS, MED_MUSCLE, MIN_MUSCLE, SUTURE, buildSoftTissue, smooth } from "./glute/gluteTissue";

// Right hip built on CT-derived bone meshes (HuBMAP HRA, Visible Human Male,
// CC BY 4.0) with baked shading. The labrum, cartilage, cam, pincer, capsule and
// anchors are sculpted meshes fitted to the bone from measured landmarks
// (docs/3d/scripts/soft_tissue/). The gluteus medius and minimus, the bare
// footprint and the double-row repair come from glute/gluteTissue.ts, shared
// with gluterepair.com.
// Frame (meters): +Y superior, +Z anterior, lateral of this right hip is -X,
// origin at the femoral head center. The scene is scaled up by S.

const S = 40;
const MODEL_URL = "/models/2026-12-14-hip.glb";

const BONE = "#e8e0cf";
const CARTILAGE = "#9fc6e6";
const LABRUM = "#3aa7f0";
const GRAFT = "#5fcf98";
const TEAR = "#ff4d4d";
const BUMP = "#ff9b57";
const ANCHOR = "#ffffff";
const CAPSULE = "#cdb8f2";

/** Surface finishes (MeshPhysicalMaterial extras) by tissue. */
type Finish = { roughness?: number; clearcoat?: number; clearcoatRoughness?: number; sheen?: number; sheenColor?: string; sheenRoughness?: number; envMapIntensity?: number };
const F: Record<string, Finish> = {
  bone: { roughness: 0.72, clearcoat: 0.08, clearcoatRoughness: 0.6, envMapIntensity: 0.9 },
  cartilage: { roughness: 0.28, clearcoat: 0.6, clearcoatRoughness: 0.25, sheen: 0.3, sheenColor: "#e6f2ff", sheenRoughness: 0.5 },
  labrum: { roughness: 0.34, clearcoat: 0.55, clearcoatRoughness: 0.3, sheen: 0.25, sheenColor: "#cfe8ff", sheenRoughness: 0.6 },
  tear: { roughness: 0.45, clearcoat: 0.4, clearcoatRoughness: 0.35 },
  bump: { roughness: 0.6, clearcoat: 0.1 },
  implant: { roughness: 0.22, clearcoat: 0.9, clearcoatRoughness: 0.12, envMapIntensity: 1.2 },
  suture: { roughness: 0.4, sheen: 0.6, sheenColor: "#ffffff", sheenRoughness: 0.4 },
  capsule: { roughness: 0.5, sheen: 0.4, sheenColor: "#f3ecff", sheenRoughness: 0.5 },
  muscle: { roughness: 0.5, sheen: 0.3, sheenColor: "#ffd6cf", sheenRoughness: 0.45, clearcoat: 0.15, clearcoatRoughness: 0.5 },
};

const v = (a: number[]) => new THREE.Vector3(a[0], a[1], a[2]);
const RIM_N = v(L.acetabular_rim.plane_normal).normalize();
const ACET_C = v(L.acetabulum.center);

/** Femur orientation for a pose. Frame: +X medial, +Y superior, +Z anterior (right hip). */
function femurQuat(flex: number, ir: number, add = 0, out = new THREE.Quaternion()) {
  const Y = new THREE.Vector3(0, 1, 0);
  // Internal rotation about the femur's own long axis, then flexion, then adduction (knee toward the midline) about the vertical axis.
  const qIr = new THREE.Quaternion().setFromAxisAngle(Y, THREE.MathUtils.degToRad(ir));
  const qFlex = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -THREE.MathUtils.degToRad(flex));
  const qAdd = new THREE.Quaternion().setFromAxisAngle(Y, THREE.MathUtils.degToRad(add));
  return out.copy(qAdd).multiply(qFlex).multiply(qIr);
}
/** How strongly the pinch shows (0 to 1) along the motion: it starts as the cam reaches the rim. */
const pinchAt = (p: number) => smooth(0.86, 0.98, p);

/** Per-vertex contact weight on a labrum mesh where the cam meets it at the end of the motion. */
function contactWeights(labrum: THREE.Mesh, cam: THREE.Mesh) {
  labrum.updateMatrix();
  cam.updateMatrix();
  const q = femurQuat(FLEX_MAX, IR_MAX, ADD_MAX);
  const CP = cam.geometry.attributes.position;
  const pts: THREE.Vector3[] = [];
  for (let i = 0; i < CP.count; i += 12) pts.push(new THREE.Vector3().fromBufferAttribute(CP, i).applyMatrix4(cam.matrix).applyQuaternion(q));
  const box = new THREE.Box3().setFromPoints(pts).expandByScalar(0.011);
  const LP = labrum.geometry.attributes.position;
  const w = new Float32Array(LP.count);
  const x = new THREE.Vector3();
  for (let i = 0; i < LP.count; i++) {
    x.fromBufferAttribute(LP, i).applyMatrix4(labrum.matrix);
    if (!box.containsPoint(x)) continue;
    let d = Infinity;
    for (const c of pts) d = Math.min(d, x.distanceToSquared(c));
    w[i] = 1 - smooth(0.002, 0.01, Math.sqrt(d));
  }
  return w;
}

/** Labrum geometry with a colour attribute that turns red where the cam pinches it. */
function pinchGeometry(g: THREE.BufferGeometry, w: Float32Array) {
  const out = g.clone();
  out.setAttribute("color", new THREE.BufferAttribute(new Float32Array(w.length * 3).fill(1), 3));
  return out;
}
function paintPinch(g: THREE.BufferGeometry, w: Float32Array, base: string, k: number) {
  const b = new THREE.Color(base), red = new THREE.Color("#ff1f1f"), c = new THREE.Color();
  const col = g.attributes.color as THREE.BufferAttribute;
  for (let i = 0; i < w.length; i++) {
    c.copy(b).lerp(red, w[i] * k);
    col.setXYZ(i, c.r, c.g, c.b);
  }
  col.needsUpdate = true;
}

type PartProps = {
  id: PartId;
  selected: PartId | null;
  onSelect: (id: PartId) => void;
  color: string;
  opacity?: number;
  side?: THREE.Side;
  geometry?: THREE.BufferGeometry;
  position?: THREE.Vector3 | [number, number, number];
  quaternion?: THREE.Quaternion;
  scale?: THREE.Vector3 | [number, number, number];
  children?: React.ReactNode;
  roughness?: number;
  vertexColors?: boolean;
  renderOrder?: number;
  /** Vertex colours carry the full colour (not just shading): use a white base. */
  tinted?: boolean;
  finish?: Finish;
  /** Selection and hover glow (off while a colour change must read cleanly). */
  glow?: boolean;
};

function Part({ id, selected, onSelect, color, opacity = 1, side, geometry, position, quaternion, scale, children, roughness, vertexColors = false, renderOrder, tinted = false, finish = {}, glow = true }: PartProps) {
  const active = selected === id;
  const [hover, setHover] = useState(false);
  return (
    <mesh
      geometry={geometry}
      renderOrder={renderOrder}
      position={position}
      quaternion={quaternion}
      scale={scale}
      onClick={(e) => {
        e.stopPropagation();
        onSelect(id);
      }}
      onPointerOver={(e) => {
        e.stopPropagation();
        setHover(true);
        document.body.style.cursor = "pointer";
      }}
      onPointerOut={() => {
        setHover(false);
        document.body.style.cursor = "";
      }}
    >
      {children}
      <meshPhysicalMaterial
        color={tinted ? "#ffffff" : color}
        roughness={roughness ?? finish.roughness ?? 0.62}
        metalness={0.02}
        clearcoat={finish.clearcoat ?? 0}
        clearcoatRoughness={finish.clearcoatRoughness ?? 0.3}
        sheen={finish.sheen ?? 0}
        sheenColor={finish.sheenColor ?? "#ffffff"}
        sheenRoughness={finish.sheenRoughness ?? 0.5}
        envMapIntensity={finish.envMapIntensity ?? 1}
        transparent={opacity < 1}
        opacity={opacity}
        depthWrite={opacity >= 1}
        side={side ?? THREE.FrontSide}
        vertexColors={vertexColors}
        emissive={color}
        emissiveIntensity={!glow ? 0 : active ? 0.38 : hover ? 0.18 : 0}
      />
    </mesh>
  );
}

function Bone({ node, ...rest }: Omit<PartProps, "color" | "geometry"> & { node: THREE.Mesh }) {
  return (
    <Part {...rest} color={BONE} geometry={node.geometry} position={node.position} quaternion={node.quaternion} scale={node.scale} finish={F.bone} vertexColors />
  );
}

/** Soft footprint weight (0 to 1) at a femur point: feathered ellipses on the trochanter facets. */
function footprintWeight(q: THREE.Vector3) {
  let w = 0;
  for (const [f, su, sw] of FOOTPRINTS) {
    const d = q.clone().sub(v(f.center));
    const off = Math.abs(d.dot(v(f.normal)));
    const a = d.dot(v(f.up)) / (su * f.height * 0.5);
    const b = d.dot(v(f.across)) / (sw * f.width * 0.5);
    const r = Math.sqrt(a * a + b * b);
    w = Math.max(w, (1 - smooth(1.05, 1.4, r)) * (1 - smooth(0.008, 0.016, off)));
  }
  return w;
}

/** Femur with the gluteus footprint painted orange (bare bone), feathered, keeping the baked shading. */
function footprintFemur(node: THREE.Mesh) {
  const g = node.geometry.clone();
  const P = g.attributes.position;
  const shade = g.attributes.color;
  node.updateMatrix();
  const out = new Float32Array(P.count * 3);
  const bone = new THREE.Color(BONE); // three.js stores colours in linear space already
  const bare = new THREE.Color(BARE);
  const q = new THREE.Vector3();
  const c = new THREE.Color();
  for (let i = 0; i < P.count; i++) {
    q.fromBufferAttribute(P, i).applyMatrix4(node.matrix);
    c.copy(bone).lerp(bare, footprintWeight(q));
    const k = shade ? shade.getX(i) : 1;
    out[i * 3] = c.r * k;
    out[i * 3 + 1] = c.g * k;
    out[i * 3 + 2] = c.b * k;
  }
  g.setAttribute("color", new THREE.BufferAttribute(out, 3));
  return g;
}

/** Capsule that fades out toward its free edges (no hard line where it ends). */
function featheredCapsule(node: THREE.Mesh) {
  const g = node.geometry.clone();
  const P = g.attributes.position;
  const idx = g.index;
  const n = P.count;
  // Boundary edges are used by exactly one triangle.
  const edges = new Map<string, number>();
  const tri = idx ? idx.array : Array.from({ length: n }, (_, i) => i);
  for (let t = 0; t < tri.length; t += 3) {
    for (let e = 0; e < 3; e++) {
      const a = tri[t + e], b = tri[t + ((e + 1) % 3)];
      const k = a < b ? `${a}_${b}` : `${b}_${a}`;
      edges.set(k, (edges.get(k) ?? 0) + 1);
    }
  }
  const border: THREE.Vector3[] = [];
  const seen = new Set<number>();
  for (const [k, c] of edges) {
    if (c !== 1) continue;
    for (const i of k.split("_").map(Number)) if (!seen.has(i)) { seen.add(i); border.push(new THREE.Vector3().fromBufferAttribute(P, i)); }
  }
  const q = new THREE.Vector3();
  const rgba = new Float32Array(n * 4);
  const FADE = 0.006; // meters
  for (let i = 0; i < n; i++) {
    q.fromBufferAttribute(P, i);
    let d = Infinity;
    for (let j = 0; j < border.length; j += 2) d = Math.min(d, q.distanceToSquared(border[j]));
    const a = smooth(0, FADE, Math.sqrt(d));
    rgba[i * 4] = rgba[i * 4 + 1] = rgba[i * 4 + 2] = 1;
    rgba[i * 4 + 3] = a;
  }
  g.setAttribute("color", new THREE.BufferAttribute(rgba, 4));
  return g;
}

/** The torn segment of the labrum, peeled away from the rim in its middle (a lifted flap). */
function liftedTear(node: THREE.Mesh) {
  const g = node.geometry.clone();
  const P = g.attributes.position;
  const n = P.count;
  const c = new THREE.Vector3();
  for (let i = 0; i < n; i++) c.add(new THREE.Vector3().fromBufferAttribute(P, i));
  c.divideScalar(n);
  // Tangent along the tear: the farthest-apart direction from the centroid.
  let far = new THREE.Vector3(), best = 0;
  const q = new THREE.Vector3();
  for (let i = 0; i < n; i++) { q.fromBufferAttribute(P, i); const d = q.distanceToSquared(c); if (d > best) { best = d; far = q.clone(); } }
  const tan = far.sub(c).normalize();
  const half = Math.sqrt(best);
  // Peel toward the joint center and away from the rim plane.
  node.updateMatrix();
  const inv = node.matrix.clone().invert();
  const toCenter = ACET_C.clone().applyMatrix4(inv).sub(c).normalize();
  const dir = toCenter.multiplyScalar(0.8).add(RIM_N.clone().transformDirection(inv).multiplyScalar(-0.6)).normalize();
  for (let i = 0; i < n; i++) {
    q.fromBufferAttribute(P, i);
    const along = Math.abs(q.clone().sub(c).dot(tan)) / half;
    const w = 1 - smooth(0.25, 1, along);
    q.addScaledVector(dir, 0.0022 * w);
    P.setXYZ(i, q.x, q.y, q.z);
  }
  P.needsUpdate = true;
  g.computeVertexNormals();
  return g;
}

/** A sculpted mesh from the model file, placed with its node transform. */
function Mesh({ node, ...rest }: Omit<PartProps, "geometry"> & { node: THREE.Mesh }) {
  return <Part {...rest} geometry={node.geometry} position={node.position} quaternion={node.quaternion} scale={node.scale} />;
}

function Scene({
  selected,
  onSelect,
  stage,
  showGlute,
  graft,
  hideFemur,
  motion,
}: {
  selected: PartId | null;
  onSelect: (id: PartId) => void;
  stage: Stage;
  showGlute: boolean;
  graft: boolean;
  hideFemur: boolean;
  motion: number;
}) {
  const { nodes } = useGLTF(MODEL_URL, false, true) as unknown as { nodes: Record<string, THREE.Mesh> };
  const p = { selected, onSelect };

  // Gluteus medius and minimus with their tendons, and the double-row repair (built only when shown).
  const glute = useMemo(() => (showGlute ? buildSoftTissue(nodes.pelvis, nodes.femur) : null), [showGlute, nodes]);
  const bareFemur = useMemo(() => (showGlute ? footprintFemur(nodes.femur) : null), [showGlute, nodes]);
  const gm = glute ? (stage === "before" ? glute.before : glute.after) : null;
  const capsule = useMemo(() => featheredCapsule(nodes.capsule), [nodes]);
  const tear = useMemo(() => liftedTear(nodes.labrum_tear), [nodes]);
  const at = (n: THREE.Mesh) => ({ position: n.position, quaternion: n.quaternion, scale: n.scale });

  // Motion: the femur and everything on it turn about the femoral head center.
  const { flex, ir, add } = poseAt(motion);
  const femurQ = useMemo(() => femurQuat(flex, ir, add), [flex, ir, add]);
  const moving = motion > 0.001;
  const wIntact = useMemo(() => contactWeights(nodes.labrum_intact, nodes.cam), [nodes]);
  const labIntact = useMemo(() => pinchGeometry(nodes.labrum_intact.geometry, wIntact), [nodes, wIntact]);
  const pinch = stage === "before" ? pinchAt(motion) : 0;
  useEffect(() => paintPinch(labIntact, wIntact, LABRUM, pinch), [labIntact, wIntact, pinch]);

  return (
    <group scale={S}>
      <Bone {...p} id="pelvis" node={nodes.pelvis} />
      <group quaternion={femurQ}>
      {!hideFemur &&
        (bareFemur && stage === "before" ? (
          <Part {...p} id="femur" color={BONE} geometry={bareFemur} position={nodes.femur.position} quaternion={nodes.femur.quaternion} scale={nodes.femur.scale} finish={F.bone} vertexColors tinted />
        ) : (
          // After surgery the femur carries the osteoplasty (deeper head-neck offset), so the motion clears the repaired labrum.
          <Bone {...p} id="femur" node={stage === "after" && nodes.femur_after ? nodes.femur_after : nodes.femur} />
        ))}

      <Mesh {...p} id="cartilage" color={CARTILAGE} node={nodes.cartilage_acetabulum} finish={F.cartilage} opacity={0.95} />
      {!hideFemur && <Mesh {...p} id="cartilage" color={CARTILAGE} node={nodes.cartilage_femoral} finish={F.cartilage} opacity={0.6} />}
      {stage === "before" && !hideFemur && <Mesh {...p} id="cam" color={BUMP} node={nodes.cam} finish={F.bump} />}
      </group>

      {stage === "before" ? (
        <>
          <Part {...p} id="labrum" color={LABRUM} geometry={labIntact} {...at(nodes.labrum_intact)} finish={F.labrum} vertexColors tinted glow={pinch < 0.05} />
          <Part {...p} id="labrum" color={TEAR} geometry={tear} {...at(nodes.labrum_tear)} finish={F.tear} side={THREE.DoubleSide} />
          <Mesh {...p} id="pincer" color={BUMP} node={nodes.pincer} finish={F.bump} />
        </>
      ) : (
        <>
          <Mesh {...p} id="labrum" color={graft ? GRAFT : LABRUM} node={nodes.labrum_repaired} finish={F.labrum} />
          <Mesh {...p} id="labrum" color={ANCHOR} node={nodes.anchors} finish={F.implant} />
          <Mesh {...p} id="labrum" color={ANCHOR} node={nodes.sutures} finish={F.suture} />
        </>
      )}

      {!hideFemur && !moving && <Part {...p} id="capsule" color={CAPSULE} geometry={capsule} {...at(nodes.capsule)} opacity={0.24} side={THREE.DoubleSide} renderOrder={5} vertexColors finish={F.capsule} />}

      {glute && gm && (
        <>
          <Part {...p} id="gluteus-medius" color={MIN_MUSCLE} geometry={gm.min.geometry} finish={F.muscle} vertexColors tinted />
          <Part {...p} id="gluteus-medius" color={MED_MUSCLE} geometry={gm.med.geometry} finish={F.muscle} vertexColors tinted renderOrder={1} />
          {stage === "after" && (
            <>
              {[...glute.knots, ...glute.anchors].map((a, i) => (
                <Part key={i} {...p} id="gluteus-medius" color={G_ANCHOR} position={a} finish={F.implant}>
                  <sphereGeometry args={[0.0017, 16, 12]} />
                </Part>
              ))}
              {glute.sutures.map((g, i) => (
                <Part key={`s${i}`} {...p} id="gluteus-medius" color={SUTURE} geometry={g} finish={F.suture} />
              ))}
            </>
          )}
        </>
      )}
    </group>
  );
}

// Camera presets in scaled scene units (target near the joint).
const TARGET: [number, number, number] = [-0.4, 0.6, 0];
const VIEWS: Record<ViewId, { pos: [number, number, number]; target: [number, number, number] }> = {
  front: { pos: [-0.8, 1.2, 18.5], target: TARGET },
  side: { pos: [-18.5, 1.2, 2.5], target: TARGET },
  // Close on the anterosuperior rim, where the cam meets the labrum at the end of the motion.
  motion: (() => {
    const contact = new THREE.Vector3(-0.017, 0.0248, 0.0081).multiplyScalar(S);
    const dir = new THREE.Vector3(-0.8, 0.5, -0.3).normalize();
    return { pos: contact.clone().addScaledVector(dir, 7.5).toArray() as [number, number, number], target: contact.toArray() as [number, number, number] };
  })(),
  inside: {
    pos: RIM_N.clone().multiplyScalar(S * 0.15).add(ACET_C.clone().multiplyScalar(S)).toArray() as [number, number, number],
    target: ACET_C.clone().multiplyScalar(S).toArray() as [number, number, number],
  },
};

/** A soft light that rides with the camera, so the inside of the socket is never in the dark. */
function Headlight() {
  const { camera } = useThree();
  const light = useRef<THREE.PointLight>(null);
  useFrame(() => light.current?.position.copy(camera.position));
  return <pointLight ref={light} intensity={18} distance={0} decay={1.2} color="#fff6ea" />;
}

function CameraRig({ view, controls }: { view: ViewId; controls: React.RefObject<OrbitControlsImpl | null> }) {
  const { camera } = useThree();
  useEffect(() => {
    const vw = VIEWS[view];
    camera.position.set(...vw.pos);
    controls.current?.target.set(...vw.target);
    controls.current?.update();
  }, [view, camera, controls]);
  return null;
}

export default function HipModel3D({
  selected,
  onSelect,
  stage,
  view,
  showGlute,
  graft,
  hideFemur,
  autoRotate,
  motion = 0,
}: {
  selected: PartId | null;
  onSelect: (id: PartId) => void;
  stage: Stage;
  view: ViewId;
  showGlute: boolean;
  graft: boolean;
  hideFemur: boolean;
  autoRotate: boolean;
  motion?: number;
}) {
  const controls = useRef<OrbitControlsImpl | null>(null);
  return (
    <Canvas camera={{ position: VIEWS.front.pos, fov: 38, near: 0.05, far: 200 }} dpr={[1, 2]} gl={{ antialias: true, preserveDrawingBuffer: true }} aria-hidden="true">
      <color attach="background" args={["#0c1124"]} />
      <hemisphereLight args={["#ffffff", "#3a4366", 0.35]} />
      <directionalLight position={[-6, 8, 10]} intensity={1.25} />
      <directionalLight position={[8, -2, -6]} intensity={0.35} />
      <Headlight />
      {/* Soft studio reflections, built locally (no image download). */}
      <Environment resolution={128} frames={1}>
        <Lightformer form="rect" intensity={2.2} position={[0, 6, 8]} scale={[12, 5, 1]} />
        <Lightformer form="rect" intensity={1.1} position={[-9, 2, 2]} rotation-y={Math.PI / 2} scale={[8, 6, 1]} />
        <Lightformer form="rect" intensity={0.8} color="#bcd4ff" position={[9, 1, -3]} rotation-y={-Math.PI / 2} scale={[8, 6, 1]} />
        <Lightformer form="ring" intensity={0.6} position={[0, -6, 0]} rotation-x={Math.PI / 2} scale={6} />
      </Environment>
      <Suspense fallback={null}>
        <Scene selected={selected} onSelect={onSelect} stage={stage} showGlute={showGlute} graft={graft} hideFemur={hideFemur} motion={motion} />
      </Suspense>
      <OrbitControls ref={controls} makeDefault enablePan={false} minDistance={1.5} maxDistance={25} autoRotate={autoRotate} autoRotateSpeed={0.5} />
      <CameraRig view={view} controls={controls} />
    </Canvas>
  );
}

useGLTF.preload(MODEL_URL, false, true);
