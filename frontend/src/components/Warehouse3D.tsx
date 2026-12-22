import React, { Component, useMemo, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Float, Grid, OrbitControls, RoundedBox } from "@react-three/drei";
import * as THREE from "three";
import { AlertTriangle, Box, CheckCircle2, Layers, XCircle } from "lucide-react";
import type { Product } from "../types/api";

export interface WarehouseNodeItem {
  id: number;
  sku: string;
  name: string;
  category: string;
  quantity: number;
  reorder_threshold: number;
  unit_price: string;
  is_low_stock: boolean;
}

const SHOWCASE_NODES: WarehouseNodeItem[] = [
  {
    id: 1,
    sku: "ELEC-USB-C-HUB",
    name: "7-in-1 USB-C Docking Hub",
    category: "Electronics",
    quantity: 42,
    reorder_threshold: 15,
    unit_price: "49.99",
    is_low_stock: false,
  },
  {
    id: 2,
    sku: "ELEC-MECH-KB",
    name: "Wireless Mechanical Keyboard",
    category: "Electronics",
    quantity: 5,
    reorder_threshold: 12,
    unit_price: "89.00",
    is_low_stock: true,
  },
  {
    id: 3,
    sku: "ELEC-4K-WEBCAM",
    name: "4K Studio Conference Webcam",
    category: "Electronics",
    quantity: 0,
    reorder_threshold: 8,
    unit_price: "129.50",
    is_low_stock: true,
  },
  {
    id: 4,
    sku: "ERGO-STAND-PRO",
    name: "Aluminum Laptop Stand",
    category: "Office Ergonomics",
    quantity: 28,
    reorder_threshold: 10,
    unit_price: "39.00",
    is_low_stock: false,
  },
  {
    id: 5,
    sku: "ERGO-CHAIR-LUM",
    name: "Ergonomic Mesh Task Chair",
    category: "Office Ergonomics",
    quantity: 4,
    reorder_threshold: 6,
    unit_price: "249.00",
    is_low_stock: true,
  },
  {
    id: 6,
    sku: "PACK-BOX-MED",
    name: "Corrugated Shipping Box",
    category: "Packaging",
    quantity: 120,
    reorder_threshold: 40,
    unit_price: "1.85",
    is_low_stock: false,
  },
];

function getNodeColor(item: WarehouseNodeItem): string {
  if (item.quantity === 0) return "#f43f5e";
  if (item.is_low_stock || item.quantity <= item.reorder_threshold) return "#f59e0b";
  return "#22d3ee";
}

function getStockLabel(item: WarehouseNodeItem): { label: string; className: string } {
  if (item.quantity === 0) return { label: "Out of Stock", className: "badge badge-danger" };
  if (item.is_low_stock || item.quantity <= item.reorder_threshold) {
    return { label: "Low Stock", className: "badge badge-warn" };
  }
  return { label: "Optimal Stock", className: "badge badge-ok" };
}

function isWebGLAvailable(): boolean {
  if (typeof window === "undefined") return false;
  try {
    const canvas = document.createElement("canvas");
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext("webgl") || canvas.getContext("experimental-webgl"))
    );
  } catch {
    return false;
  }
}

class WebGLErrorBoundary extends Component<
  { fallback: React.ReactNode; children: React.ReactNode },
  { hasError: boolean }
> {
  constructor(props: { fallback: React.ReactNode; children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback;
    }
    return this.props.children;
  }
}

function ProductNodeMesh({
  item,
  position,
  isSelected,
  onSelect,
}: {
  item: WarehouseNodeItem;
  position: [number, number, number];
  isSelected: boolean;
  onSelect: (item: WarehouseNodeItem) => void;
}) {
  const meshRef = useRef<THREE.Mesh>(null);
  const [hovered, setHovered] = useState(false);
  const color = getNodeColor(item);
  const heightScale = Math.min(1.5, Math.max(0.45, 0.45 + item.quantity / 60));

  useFrame((state) => {
    if (!meshRef.current) return;
    if (item.quantity <= item.reorder_threshold) {
      const pulse = 1 + Math.sin(state.clock.elapsedTime * 3.2) * 0.06;
      meshRef.current.scale.set(pulse, heightScale * pulse, pulse);
    } else {
      const targetScale = hovered || isSelected ? 1.12 : 1;
      meshRef.current.scale.set(targetScale, heightScale * targetScale, targetScale);
    }
  });

  return (
    <Float speed={1.5} rotationIntensity={0.12} floatIntensity={0.14}>
      <mesh
        ref={meshRef}
        position={position}
        onClick={(e) => {
          e.stopPropagation();
          onSelect(item);
        }}
        onPointerOver={(e) => {
          e.stopPropagation();
          setHovered(true);
          document.body.style.cursor = "pointer";
        }}
        onPointerOut={() => {
          setHovered(false);
          document.body.style.cursor = "auto";
        }}
      >
        <boxGeometry args={[0.72, 0.72, 0.72]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={isSelected ? 1.1 : hovered ? 0.85 : 0.42}
          roughness={0.22}
          metalness={0.55}
        />
      </mesh>
    </Float>
  );
}

function ShelfRack({
  position,
  items,
  selectedId,
  onSelect,
}: {
  position: [number, number, number];
  items: WarehouseNodeItem[];
  selectedId: number | null;
  onSelect: (item: WarehouseNodeItem) => void;
}) {
  return (
    <group position={position}>
      {/* Main shelf frame */}
      <RoundedBox args={[4.6, 0.14, 1.5]} position={[0, -0.55, 0]} radius={0.04}>
        <meshStandardMaterial color="#161f3d" metalness={0.7} roughness={0.3} />
      </RoundedBox>
      <RoundedBox args={[4.6, 0.12, 1.5]} position={[0, 1.1, 0]} radius={0.04}>
        <meshStandardMaterial
          color="#1e294f"
          emissive="#8b5cf6"
          emissiveIntensity={0.25}
          metalness={0.7}
          roughness={0.3}
        />
      </RoundedBox>

      {/* Glowing vertical pillars */}
      {[-2.15, 2.15].map((x) =>
        [-0.62, 0.62].map((z) => (
          <mesh key={`${x}-${z}`} position={[x, 0.28, z]}>
            <cylinderGeometry args={[0.05, 0.05, 1.85, 12]} />
            <meshStandardMaterial
              color="#312e81"
              emissive="#8b5cf6"
              emissiveIntensity={0.45}
              metalness={0.8}
              roughness={0.2}
            />
          </mesh>
        ))
      )}

      {/* Product Nodes */}
      {items.map((item, idx) => {
        const xOffset = -1.35 + idx * 1.35;
        return (
          <ProductNodeMesh
            key={item.id}
            item={item}
            position={[xOffset, 0.15, 0]}
            isSelected={selectedId === item.id}
            onSelect={onSelect}
          />
        );
      })}
    </group>
  );
}

function WarehouseFallback({
  items,
  selected,
  onSelect,
}: {
  items: WarehouseNodeItem[];
  selected: WarehouseNodeItem | null;
  onSelect: (item: WarehouseNodeItem) => void;
}) {
  return (
    <div
      style={{
        height: "100%",
        padding: "20px",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        background:
          "radial-gradient(circle at 50% 20%, rgba(139, 92, 246, 0.18), rgba(5, 7, 14, 0.96))",
      }}
      data-testid="warehouse-fallback"
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <span className="badge badge-violet">
          <Layers size={13} /> Interactive Shelf Map (2D Fallback)
        </span>
        <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
          Click any SKU node to inspect
        </span>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(145px, 1fr))",
          gap: "12px",
          margin: "16px 0",
        }}
      >
        {items.slice(0, 9).map((item) => {
          const color = getNodeColor(item);
          const isSelected = selected?.id === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelect(item)}
              style={{
                textAlign: "left",
                padding: "12px",
                borderRadius: "12px",
                cursor: "pointer",
                background: isSelected ? "rgba(34, 211, 238, 0.14)" : "rgba(13, 19, 38, 0.85)",
                border: `1px solid ${isSelected ? "#22d3ee" : color}`,
                boxShadow: `0 0 18px ${color}26`,
                color: "var(--text-primary)",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span className="font-mono" style={{ fontSize: "0.72rem", color }}>
                  {item.sku}
                </span>
                <Box size={14} color={color} />
              </div>
              <div style={{ fontSize: "0.84rem", fontWeight: 600, marginTop: "6px" }}>
                {item.name}
              </div>
              <div style={{ fontSize: "0.76rem", color: "var(--text-secondary)", marginTop: "4px" }}>
                Qty: <strong>{item.quantity}</strong> · Min: {item.reorder_threshold}
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}

export function Warehouse3D({
  products,
  title = "Live 3D Inventory Twin",
  subtitle,
}: {
  products?: Product[];
  title?: string;
  subtitle?: string;
}) {
  const items: WarehouseNodeItem[] = useMemo(() => {
    if (products && products.length > 0) {
      return products.slice(0, 9).map((p) => ({
        id: p.id,
        sku: p.sku,
        name: p.name,
        category: p.category,
        quantity: p.quantity,
        reorder_threshold: p.reorder_threshold,
        unit_price: p.unit_price,
        is_low_stock: p.is_low_stock,
      }));
    }
    return SHOWCASE_NODES;
  }, [products]);

  const [selected, setSelected] = useState<WarehouseNodeItem | null>(items[0] ?? null);
  const webglReady = useMemo(() => isWebGLAvailable(), []);

  const racks = useMemo(() => {
    const groups: WarehouseNodeItem[][] = [];
    for (let i = 0; i < items.length; i += 3) {
      groups.push(items.slice(i, i + 3));
    }
    return groups;
  }, [items]);

  const activeSelected =
    items.find((i) => i.id === selected?.id) ?? items[0] ?? null;

  const fallbackUI = (
    <WarehouseFallback items={items} selected={activeSelected} onSelect={setSelected} />
  );

  return (
    <div className="glass-card warehouse-stage" data-testid="warehouse-3d-container">
      {/* Top Overlay */}
      <div
        style={{
          position: "absolute",
          top: 14,
          left: 16,
          right: 16,
          zIndex: 10,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          pointerEvents: "none",
        }}
      >
        <div>
          <div style={{ fontSize: "0.86rem", fontWeight: 700, color: "#fff" }}>{title}</div>
          <div style={{ fontSize: "0.75rem", color: "var(--text-secondary)" }}>
            {subtitle ??
              (products && products.length > 0
                ? `Reflecting ${items.length} live PostgreSQL SKUs · Drag to orbit · Click node`
                : "Interactive 3D Warehouse Preview · Drag to orbit · Click any glowing SKU")}
          </div>
        </div>
        <div style={{ display: "flex", gap: "8px" }}>
          <span className="badge badge-cyan">Optimal</span>
          <span className="badge badge-warn">Low</span>
          <span className="badge badge-danger">Out</span>
        </div>
      </div>

      {webglReady ? (
        <WebGLErrorBoundary fallback={fallbackUI}>
          <Canvas camera={{ position: [0, 3.6, 8.2], fov: 44 }} dpr={[1, 2]}>
            <color attach="background" args={["#060914"]} />
            <fog attach="fog" args={["#060914", 9, 22]} />
            <ambientLight intensity={0.55} />
            <pointLight position={[-5, 6, 5]} intensity={1.8} color="#8b5cf6" />
            <pointLight position={[5, 5, 4]} intensity={1.6} color="#22d3ee" />
            <directionalLight position={[0, 8, 2]} intensity={0.8} color="#ffffff" />

            <Grid
              position={[0, -0.64, 0]}
              args={[24, 24]}
              cellSize={0.7}
              cellThickness={0.6}
              cellColor="#1e293b"
              sectionSize={2.8}
              sectionThickness={1}
              sectionColor="#6d28d9"
              fadeDistance={18}
              infiniteGrid
            />

            {racks.map((rackItems, rackIdx) => {
              const zPos = (rackIdx - (racks.length - 1) / 2) * 2.5;
              return (
                <ShelfRack
                  key={rackIdx}
                  position={[0, 0, zPos]}
                  items={rackItems}
                  selectedId={activeSelected?.id ?? null}
                  onSelect={setSelected}
                />
              );
            })}

            <OrbitControls
              enablePan={false}
              minDistance={4.5}
              maxDistance={13}
              maxPolarAngle={Math.PI / 2.15}
              autoRotate
              autoRotateSpeed={0.55}
            />
          </Canvas>
        </WebGLErrorBoundary>
      ) : (
        fallbackUI
      )}

      {/* Selected SKU HUD */}
      {activeSelected && (
        <div
          className="glass-card"
          style={{
            position: "absolute",
            bottom: 14,
            left: 16,
            right: 16,
            zIndex: 10,
            padding: "12px 16px",
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "12px",
            background: "rgba(6, 9, 20, 0.86)",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
            {activeSelected.quantity === 0 ? (
              <XCircle size={20} color="#f43f5e" />
            ) : activeSelected.is_low_stock ? (
              <AlertTriangle size={20} color="#f59e0b" />
            ) : (
              <CheckCircle2 size={20} color="#22d3ee" />
            )}
            <div>
              <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                <span className="font-mono" style={{ fontSize: "0.78rem", color: "#22d3ee" }}>
                  {activeSelected.sku}
                </span>
                <span className={getStockLabel(activeSelected).className}>
                  {getStockLabel(activeSelected).label}
                </span>
              </div>
              <div style={{ fontWeight: 600, fontSize: "0.92rem", marginTop: "2px" }}>
                {activeSelected.name}
              </div>
            </div>
          </div>

          <div style={{ display: "flex", gap: "18px", fontSize: "0.82rem", color: "var(--text-secondary)" }}>
            <div>
              Category: <strong style={{ color: "#fff" }}>{activeSelected.category}</strong>
            </div>
            <div>
              On Hand: <strong style={{ color: "#fff" }}>{activeSelected.quantity}</strong>
            </div>
            <div>
              Threshold: <strong style={{ color: "#fff" }}>{activeSelected.reorder_threshold}</strong>
            </div>
            <div>
              Unit Price: <strong style={{ color: "#fff" }}>${activeSelected.unit_price}</strong>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
