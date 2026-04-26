// src/components/Graph3D.jsx — STABLE: init once, tooltip always in DOM
import React, { useEffect, useRef } from 'react';
import * as THREE from 'three';

const COLORS = {
  claim_active:     { hex: 0x60a5fa, emissive: 0x1e40af },
  claim_disputed:   { hex: 0xf87171, emissive: 0x7f1d1d },
  claim_superseded: { hex: 0x4b5563, emissive: 0x1f2937 },
  topic:            { hex: 0xa78bfa, emissive: 0x4c1d95 },
  entity:           { hex: 0x34d399, emissive: 0x064e3b },
};
const EDGE_COLORS = {
  SUPPORTS:    new THREE.Color(0x34d399),
  CONTRADICTS: new THREE.Color(0xf87171),
  BELONGS_TO:  new THREE.Color(0xfbbf24),
  MENTIONS:    new THREE.Color(0x818cf8),
  default:     new THREE.Color(0x1e3a5f),
};

function getSize(node) {
  if (node.type === 'topic')  return 5;
  if (node.type === 'entity') return 2.5;
  return 3 + (node.confidence || 0.5) * 2.5;
}

// Create tooltip ONCE at module level — survives all re-renders and hot reloads
let TOOLTIP = null;
function getTooltip() {
  if (!TOOLTIP || !document.body.contains(TOOLTIP)) {
    TOOLTIP = document.createElement('div');
    TOOLTIP.id = 'graphmind-tooltip';
    TOOLTIP.style.cssText = [
      'position:fixed',
      'pointer-events:none',
      'z-index:99999',
      'background:rgba(8,12,24,0.97)',
      'border:1px solid rgba(96,165,250,0.35)',
      'border-radius:10px',
      'padding:12px 15px',
      'font-family:Space Grotesk,system-ui,sans-serif',
      'font-size:12px',
      'color:#cbd5e1',
      'max-width:250px',
      'line-height:1.55',
      'display:none',
      'box-shadow:0 8px 32px rgba(0,0,0,0.8)',
      'top:0',
      'left:0',
    ].join(';');
    document.body.appendChild(TOOLTIP);
  }
  return TOOLTIP;
}

export default function Graph3D({ data, onNodeClick }) {
  const mountRef    = useRef(null);
  const rendererRef = useRef(null);
  const sceneRef    = useRef(null);
  const cameraRef   = useRef(null);
  const nodesRef    = useRef([]);
  const edgesRef    = useRef([]);
  const frameRef    = useRef(0);
  const hovRef      = useRef(null);
  const sphRef      = useRef({ theta: 0.4, phi: 1.3, r: 280 });
  const mouseRef    = useRef(new THREE.Vector2(-9, -9));
  const mousePxRef  = useRef({ x: 0, y: 0 });
  const dragRef     = useRef(false);
  const lastXYRef   = useRef({ x:0, y:0 });
  const onClickRef  = useRef(onNodeClick);
  useEffect(() => { onClickRef.current = onNodeClick; }, [onNodeClick]);

  // ── INIT ONCE ────────────────────────────────────────────────────
  useEffect(() => {
    const mount = mountRef.current;
    if (!mount || rendererRef.current) return;

    const tip = getTooltip();

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(mount.clientWidth, mount.clientHeight);
    renderer.setClearColor(0x000000, 0);
    mount.appendChild(renderer.domElement);
    rendererRef.current = renderer;

    const scene  = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(50, mount.clientWidth / mount.clientHeight, 0.1, 4000);
    sceneRef.current  = scene;
    cameraRef.current = camera;

    // Lights
    scene.add(new THREE.AmbientLight(0x111827, 1.2));
    const key = new THREE.DirectionalLight(0x93c5fd, 1.2);
    key.position.set(1, 1, 1); scene.add(key);
    const fill = new THREE.DirectionalLight(0x7c3aed, 0.4);
    fill.position.set(-1, -0.5, -1); scene.add(fill);

    // Starfield
    const sp = new Float32Array(3000 * 3);
    for (let i = 0; i < sp.length; i++) sp[i] = (Math.random() - 0.5) * 3000;
    const sg = new THREE.BufferGeometry();
    sg.setAttribute('position', new THREE.BufferAttribute(sp, 3));
    scene.add(new THREE.Points(sg, new THREE.PointsMaterial({ color: 0x1e293b, size: 0.6, transparent: true, opacity: 0.5 })));

    function updateCam() {
      const { theta, phi, r } = sphRef.current;
      camera.position.set(
        r * Math.sin(phi) * Math.sin(theta),
        r * Math.cos(phi),
        r * Math.sin(phi) * Math.cos(theta),
      );
      camera.lookAt(0, 0, 0);
    }
    updateCam();

    const el = renderer.domElement;
    el.style.cursor = 'grab';

    el.addEventListener('mousedown', e => {
      dragRef.current = true;
      lastXYRef.current = { x: e.clientX, y: e.clientY };
      el.style.cursor = 'grabbing';
    });
    el.addEventListener('mouseup', () => {
      dragRef.current = false;
      el.style.cursor = hovRef.current ? 'pointer' : 'grab';
    });
    el.addEventListener('mouseleave', () => {
      dragRef.current = false;
      getTooltip().style.display = 'none';
      if (hovRef.current) {
        hovRef.current.mesh.material.emissiveIntensity = 0.2;
        hovRef.current.mesh.scale.setScalar(1);
        hovRef.current = null;
      }
    });
    el.addEventListener('mousemove', e => {
      const rect = el.getBoundingClientRect();
      mouseRef.current.x =  ((e.clientX - rect.left) / rect.width)  * 2 - 1;
      mouseRef.current.y = -((e.clientY - rect.top)  / rect.height) * 2 + 1;
      mousePxRef.current = { x: e.clientX, y: e.clientY };
      if (dragRef.current) {
        sphRef.current.theta -= (e.clientX - lastXYRef.current.x) * 0.004;
        sphRef.current.phi    = Math.max(0.2, Math.min(Math.PI - 0.2,
          sphRef.current.phi - (e.clientY - lastXYRef.current.y) * 0.004));
        lastXYRef.current = { x: e.clientX, y: e.clientY };
        updateCam();
      }
      // Update tooltip position every move
      const t = getTooltip();
      t.style.left = Math.min(e.clientX + 18, window.innerWidth - 270) + 'px';
      t.style.top  = Math.max(e.clientY - 10, 70) + 'px';
    });
    el.addEventListener('wheel', e => {
      e.preventDefault();
      sphRef.current.r = Math.max(80, Math.min(900, sphRef.current.r + e.deltaY * 0.35));
      updateCam();
    }, { passive: false });
    el.addEventListener('click', () => {
      const ray = new THREE.Raycaster();
      ray.setFromCamera(mouseRef.current, camera);
      const hits = ray.intersectObjects(nodesRef.current.map(n => n.mesh), true);
      if (hits.length && onClickRef.current) {
        const hit = hits[0].object;
        const nd  = nodesRef.current.find(n => n.mesh === hit || n.mesh === hit.parent);
        if (nd) {
          // Hide tooltip and reset all hover state
          getTooltip().style.display = 'none';
          mouseRef.current.set(-9, -9);
          if (hovRef.current) {
            hovRef.current.mesh.material.emissiveIntensity = 0.2;
            hovRef.current.mesh.scale.setScalar(1);
            hovRef.current = null;
          }
          el.style.cursor = 'grab';
          onClickRef.current(nd.data);
        }
      }
    });

    const ro = new ResizeObserver(() => {
      camera.aspect = mount.clientWidth / mount.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(mount.clientWidth, mount.clientHeight);
    });
    ro.observe(mount);

    function animate() {
      requestAnimationFrame(animate);
      frameRef.current++;
      const f     = frameRef.current;
      const nodes = nodesRef.current;
      const edges = edgesRef.current;

      if (f < 700 || f % 2 === 0) {
        for (let i = 0; i < nodes.length; i++) {
          for (let j = i + 1; j < nodes.length; j++) {
            const d    = new THREE.Vector3().subVectors(nodes[i].mesh.position, nodes[j].mesh.position);
            const dist = Math.max(d.length(), 1);
            const rep  = Math.min(100 / (dist * dist), 6);
            d.normalize().multiplyScalar(rep);
            nodes[i].vel.add(d); nodes[j].vel.sub(d);
          }
        }
        edges.forEach(e => {
          const d = new THREE.Vector3().subVectors(e.to.mesh.position, e.from.mesh.position);
          d.normalize().multiplyScalar(d.length() * 0.0018);
          e.from.vel.add(d); e.to.vel.sub(d);
        });
        nodes.forEach(n => {
          n.vel.add(n.mesh.position.clone().negate().multiplyScalar(0.001));
          n.vel.multiplyScalar(0.80);
          n.mesh.position.add(n.vel);
        });
        edges.forEach(e => {
          const p = e.line.geometry.attributes.position;
          p.setXYZ(0, e.from.mesh.position.x, e.from.mesh.position.y, e.from.mesh.position.z);
          p.setXYZ(1, e.to.mesh.position.x,   e.to.mesh.position.y,   e.to.mesh.position.z);
          p.needsUpdate = true;
        });
      }

      // Hover detection
      const ray = new THREE.Raycaster();
      ray.setFromCamera(mouseRef.current, camera);
      const hits = ray.intersectObjects(nodes.map(n => n.mesh), true);
      const tooltip = getTooltip();

      if (hits.length) {
        const hit = hits[0].object;
        const nd  = nodes.find(n => n.mesh === hit || n.mesh === hit.parent);
        if (nd) {
          if (hovRef.current && hovRef.current !== nd) {
            hovRef.current.mesh.material.emissiveIntensity = 0.2;
            hovRef.current.mesh.scale.setScalar(1);
          }
          hovRef.current = nd;
          nd.mesh.material.emissiveIntensity = 0.75;
          nd.mesh.scale.setScalar(1.2);
          el.style.cursor = 'pointer';

          const d    = nd.data;
          const text = (d.label || d.name || '');
          const pct  = d.confidence != null ? Math.round(d.confidence * 100) : null;
          const col  = pct > 70 ? '#34d399' : pct > 40 ? '#fbbf24' : '#f87171';
          const badge = d.type === 'claim'
            ? (d.status === 'disputed'
              ? '<span style="color:#f87171;font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:.6px">⚔ Disputed Claim</span>'
              : '<span style="color:#60a5fa;font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:.6px">● Active Claim</span>')
            : d.type === 'topic'
            ? '<span style="color:#a78bfa;font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:.6px">◆ Topic</span>'
            : '<span style="color:#34d399;font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:.6px">▲ Entity</span>';

          tooltip.innerHTML = `
            <div style="margin-bottom:7px">${badge}</div>
            <div style="color:#e2e8f0;font-size:12px;line-height:1.6">${text.slice(0,110)}${text.length>110?'…':''}</div>
            ${pct != null ? `
              <div style="margin-top:9px;display:flex;align-items:center;gap:8px">
                <div style="flex:1;height:3px;background:rgba(255,255,255,0.08);border-radius:2px;overflow:hidden">
                  <div style="height:100%;width:${pct}%;background:${col};border-radius:2px"></div>
                </div>
                <span style="font-size:11px;color:${col};font-weight:700;font-family:monospace">${pct}%</span>
              </div>` : ''}
            <div style="margin-top:8px;padding-top:7px;border-top:1px solid rgba(255,255,255,0.07);font-size:10px;color:#6b7280">Click to expand</div>
          `;
          tooltip.style.display = 'block';
        }
      } else {
        if (hovRef.current) {
          hovRef.current.mesh.material.emissiveIntensity = 0.2;
          hovRef.current.mesh.scale.setScalar(1);
          hovRef.current = null;
          el.style.cursor = 'grab';
        }
        tooltip.style.display = 'none';
      }

      nodes.forEach((n, i) => {
        if (n !== hovRef.current) {
          n.mesh.scale.setScalar(1 + 0.012 * Math.sin(f * 0.015 + i * 1.1));
        }
      });

      renderer.render(scene, camera);
    }
    animate();

    // NO cleanup return — Graph3D never unmounts, tooltip stays in DOM forever
  }, []);

  useEffect(() => {
    const scene = sceneRef.current;
    if (!scene) return;

    // Always clear old nodes/edges first
    nodesRef.current.forEach(n => scene.remove(n.mesh));
    edgesRef.current.forEach(e => scene.remove(e.line));
    nodesRef.current = [];
    edgesRef.current = [];
    if (hovRef.current) { hovRef.current = null; }
    frameRef.current = 0;
    getTooltip().style.display = 'none';

    // If no data, just leave graph empty
    if (!data?.nodes?.length) return;

    const map = {};
    data.nodes.forEach(node => {
      const key  = node.type === 'claim' ? 'claim_' + (node.status || 'active') : node.type;
      const col  = COLORS[key] || COLORS.claim_active;
      const size = getSize(node);
      const mat  = new THREE.MeshPhongMaterial({
        color: col.hex, emissive: col.emissive,
        emissiveIntensity: 0.2, shininess: 90,
        specular: new THREE.Color(0x334155),
      });
      const mesh = new THREE.Mesh(new THREE.SphereGeometry(size, 24, 24), mat);
      const theta = Math.random() * Math.PI * 2;
      const phi   = Math.acos(2 * Math.random() - 1);
      const r     = 30 + Math.random() * 70;
      mesh.position.set(
        r * Math.sin(phi) * Math.cos(theta),
        r * Math.sin(phi) * Math.sin(theta),
        r * Math.cos(phi),
      );
      scene.add(mesh);
      const entry = { mesh, data: node, vel: new THREE.Vector3() };
      nodesRef.current.push(entry);
      map[node.id] = entry;
    });

    data.edges.forEach(edge => {
      const from = map[edge.from], to = map[edge.to];
      if (!from || !to) return;
      const color   = EDGE_COLORS[edge.type] || EDGE_COLORS.default;
      const isMajor = edge.type === 'SUPPORTS' || edge.type === 'CONTRADICTS';
      const geo  = new THREE.BufferGeometry().setFromPoints([
        from.mesh.position.clone(), to.mesh.position.clone(),
      ]);
      const line = new THREE.Line(geo, new THREE.LineBasicMaterial({
        color, transparent: true, opacity: isMajor ? 0.7 : 0.22,
      }));
      scene.add(line);
      edgesRef.current.push({ line, from, to });
    });
  }, [data]);

  return <div ref={mountRef} style={{ width:'100%', height:'100%' }} />;
}
