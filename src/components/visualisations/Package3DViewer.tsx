import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { ContactShadows, Html, OrbitControls } from '@react-three/drei';
import * as THREE from 'three';
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib';
import { Box, Eye, RotateCcw, Smartphone } from 'lucide-react';
import type {
  DeclarationFieldKey,
  DeclarationZone,
  ExtractedDeclarations,
  PackageModelType,
} from '../../types';
import { createPackageTexture } from '../../utils/labelTextures';
import { Button } from '../common/Button';
import { ProductImageViewer } from '../product/ProductImageViewer';

interface Package3DViewerProps {
  modelType: PackageModelType;
  productName: string;
  brand: string;
  frontImageUrl: string;
  backImageUrl?: string;
  extracted?: ExtractedDeclarations;
  declarationZones?: DeclarationZone[];
  selectedField?: DeclarationFieldKey | null;
  onSelectField?: (field: DeclarationFieldKey) => void;
}

interface PackageMeshProps {
  modelType: PackageModelType;
  frontTex: THREE.CanvasTexture;
  backTex: THREE.CanvasTexture;
  selectedZone?: DeclarationZone;
  targetYaw: number;
}

const PackageMesh: React.FC<PackageMeshProps> = ({
  modelType,
  frontTex,
  backTex,
  selectedZone,
  targetYaw,
}) => {
  const groupRef = useRef<THREE.Group>(null);

  useFrame((_, delta) => {
    if (!groupRef.current) return;
    // Gently lerp yaw when user switches Front/Back view or clicks a declaration
    groupRef.current.rotation.y = THREE.MathUtils.lerp(
      groupRef.current.rotation.y,
      targetYaw,
      Math.min(1, delta * 5)
    );
  });

  // Combine front + back textures side-by-side on cylindrical wrap when needed
  const wrapTexture = useMemo(() => {
    if (modelType !== 'silver_can' && modelType !== 'amber_jar') return null;
    const canvas = document.createElement('canvas');
    canvas.width = 2048;
    canvas.height = 1024;
    const ctx = canvas.getContext('2d')!;
    const fImg = frontTex.image as HTMLCanvasElement;
    const bImg = backTex.image as HTMLCanvasElement;
    ctx.drawImage(bImg, 0, 0, 1024, 1024);
    ctx.drawImage(fImg, 1024, 0, 1024, 1024);
    const tex = new THREE.CanvasTexture(canvas);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.needsUpdate = true;
    return tex;
  }, [modelType, frontTex, backTex]);

  useEffect(() => {
    return () => {
      wrapTexture?.dispose();
    };
  }, [wrapTexture]);

  return (
    <group ref={groupRef} position={[0, 0.08, 0]}>
      {modelType === 'silver_can' && (
        <group>
          {/* Brushed Metallic Body */}
          <mesh castShadow receiveShadow>
            <cylinderGeometry args={[0.74, 0.74, 1.95, 48]} />
            <meshStandardMaterial color="#C8CCD2" metalness={0.82} roughness={0.24} />
          </mesh>
          {/* Top & Bottom Crimped Rims */}
          <mesh position={[0, 0.98, 0]} rotation={[Math.PI / 2, 0, 0]}>
            <torusGeometry args={[0.73, 0.032, 16, 48]} />
            <meshStandardMaterial color="#D8DCE0" metalness={0.88} roughness={0.18} />
          </mesh>
          <mesh position={[0, -0.98, 0]} rotation={[Math.PI / 2, 0, 0]}>
            <torusGeometry args={[0.73, 0.032, 16, 48]} />
            <meshStandardMaterial color="#A8ACB2" metalness={0.85} roughness={0.26} />
          </mesh>
          {/* Cream Printed Label Sleeve */}
          {wrapTexture && (
            <mesh rotation={[0, -Math.PI / 2, 0]}>
              <cylinderGeometry args={[0.752, 0.752, 1.56, 48, 1, true]} />
              <meshStandardMaterial map={wrapTexture} roughness={0.55} metalness={0.04} />
            </mesh>
          )}
        </group>
      )}

      {modelType === 'amber_jar' && (
        <group>
          {/* Inner Golden Honey */}
          <mesh position={[0, -0.08, 0]}>
            <cylinderGeometry args={[0.64, 0.64, 1.46, 40]} />
            <meshStandardMaterial color="#D97E24" roughness={0.22} metalness={0.05} />
          </mesh>
          {/* Translucent Amber Glass Body */}
          <mesh position={[0, -0.05, 0]} castShadow>
            <cylinderGeometry args={[0.7, 0.7, 1.62, 48]} />
            <meshPhysicalMaterial
              color="#A54A14"
              roughness={0.14}
              metalness={0.05}
              transparent
              opacity={0.72}
              clearcoat={0.9}
              clearcoatRoughness={0.1}
            />
          </mesh>
          {/* Brass Twist Lid */}
          <mesh position={[0, 0.88, 0]} castShadow>
            <cylinderGeometry args={[0.52, 0.52, 0.24, 40]} />
            <meshStandardMaterial color="#B98A53" metalness={0.78} roughness={0.28} />
          </mesh>
          {/* Textured Wrap Label */}
          {wrapTexture && (
            <mesh position={[0, -0.06, 0]} rotation={[0, -Math.PI / 2, 0]}>
              <cylinderGeometry args={[0.712, 0.712, 1.12, 48, 1, true]} />
              <meshStandardMaterial map={wrapTexture} roughness={0.68} />
            </mesh>
          )}
        </group>
      )}

      {(modelType === 'cookie_packet' || modelType === 'rice_pouch') && (
        <group>
          {/* Foil/Kraft Body */}
          <mesh castShadow receiveShadow>
            <boxGeometry
              args={modelType === 'cookie_packet' ? [1.46, 1.92, 0.36] : [1.42, 2.02, 0.44]}
            />
            <meshStandardMaterial
              color={modelType === 'cookie_packet' ? '#35201D' : '#C9AA80'}
              roughness={modelType === 'cookie_packet' ? 0.38 : 0.72}
              metalness={modelType === 'cookie_packet' ? 0.16 : 0.02}
            />
          </mesh>
          {/* Top & Bottom Foil Crimps */}
          <mesh position={[0, modelType === 'cookie_packet' ? 1.0 : 1.05, 0]}>
            <boxGeometry args={[1.48, 0.1, 0.06]} />
            <meshStandardMaterial
              color={modelType === 'cookie_packet' ? '#241412' : '#B08D62'}
              roughness={0.45}
            />
          </mesh>
          <mesh position={[0, modelType === 'cookie_packet' ? -1.0 : -1.05, 0]}>
            <boxGeometry args={[1.48, 0.1, 0.06]} />
            <meshStandardMaterial
              color={modelType === 'cookie_packet' ? '#241412' : '#B08D62'}
              roughness={0.45}
            />
          </mesh>
          {/* Front Printed Face */}
          <mesh position={[0, 0, modelType === 'cookie_packet' ? 0.186 : 0.226]}>
            <planeGeometry args={[1.36, 1.82]} />
            <meshStandardMaterial map={frontTex} roughness={0.46} />
          </mesh>
          {/* Back Printed Face */}
          <mesh
            position={[0, 0, modelType === 'cookie_packet' ? -0.186 : -0.226]}
            rotation={[0, Math.PI, 0]}
          >
            <planeGeometry args={[1.36, 1.82]} />
            <meshStandardMaterial map={backTex} roughness={0.46} />
          </mesh>
        </group>
      )}

      {/* Selected Declaration Floating Callout Pin */}
      {selectedZone && (
        <Html position={selectedZone.anchor3D} center distanceFactor={6}>
          <div className="pointer-events-none min-w-[165px] max-w-[220px] rounded border border-burntOrange bg-cream/95 px-3 py-2 text-left shadow-elevated">
            <div className="flex items-center justify-between gap-2">
              <span className="text-[10px] font-bold uppercase tracking-wider text-burntOrange">
                {selectedZone.label}
              </span>
              <span
                className={`rounded px-1.5 py-0.5 text-[9px] font-bold ${
                  selectedZone.verified
                    ? 'bg-status-compliantBg text-status-compliant'
                    : 'bg-status-violationBg text-status-violation'
                }`}
              >
                {selectedZone.verified ? 'VERIFIED' : 'ISSUE'}
              </span>
            </div>
            <p className="mt-0.5 text-xs font-semibold text-mahogany">
              {selectedZone.value || 'Missing / Unreadable'}
            </p>
          </div>
        </Html>
      )}
    </group>
  );
};

const CameraRig: React.FC<{
  resetTrigger: number;
  controlsRef: React.RefObject<OrbitControlsImpl | null>;
}> = ({ resetTrigger, controlsRef }) => {
  const { camera } = useThree();
  useEffect(() => {
    camera.position.set(0, 0.25, 3.6);
    if (controlsRef.current) {
      controlsRef.current.target.set(0, 0.05, 0);
      controlsRef.current.update();
    }
  }, [resetTrigger, camera, controlsRef]);
  return null;
};

export const Package3DViewer: React.FC<Package3DViewerProps> = ({
  modelType,
  productName,
  brand,
  frontImageUrl,
  backImageUrl,
  extracted,
  declarationZones = [],
  selectedField = null,
  onSelectField,
}) => {
  const [viewMode, setViewMode] = useState<'3d' | '2d'>(() =>
    typeof window !== 'undefined' && window.innerWidth < 640 ? '2d' : '3d'
  );
  const [side, setSide] = useState<'front' | 'back'>('front');
  const [resetTick, setResetTick] = useState(0);
  const controlsRef = useRef<OrbitControlsImpl | null>(null);

  const selectedZone = useMemo(
    () => declarationZones.find((z) => z.field === selectedField),
    [declarationZones, selectedField]
  );

  // Sync camera side when a declaration on back/front is selected
  useEffect(() => {
    if (selectedZone) {
      setSide(selectedZone.side);
    }
  }, [selectedZone]);

  const frontTex = useMemo(
    () =>
      createPackageTexture('front', {
        modelType,
        productName,
        brand,
        netQuantity: extracted?.net_quantity,
        mrp: extracted?.mrp,
        manufacturer: extracted?.manufacturer,
        ingredients: extracted?.ingredients,
        fssai: extracted?.fssai_license,
        batchNumber: extracted?.batch_number,
        mfgDate: extracted?.manufacturing_date,
        expiryDate: extracted?.expiry_date,
        selectedField,
        declarationZones,
      }),
    [modelType, productName, brand, extracted, selectedField, declarationZones]
  );

  const backTex = useMemo(
    () =>
      createPackageTexture('back', {
        modelType,
        productName,
        brand,
        netQuantity: extracted?.net_quantity,
        mrp: extracted?.mrp,
        manufacturer: extracted?.manufacturer,
        ingredients: extracted?.ingredients,
        fssai: extracted?.fssai_license,
        batchNumber: extracted?.batch_number,
        mfgDate: extracted?.manufacturing_date,
        expiryDate: extracted?.expiry_date,
        selectedField,
        declarationZones,
      }),
    [modelType, productName, brand, extracted, selectedField, declarationZones]
  );

  useEffect(() => {
    return () => {
      frontTex.dispose();
      backTex.dispose();
    };
  }, [frontTex, backTex]);

  const targetYaw = side === 'front' ? 0 : Math.PI;

  return (
    <div className="flex flex-col rounded-md border border-sand bg-cream shadow-card overflow-hidden">
      {/* Viewer Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-sand bg-vanilla/70 px-4 py-2.5">
        <div className="flex items-center gap-2">
          <Box className="h-4 w-4 text-burntOrange" />
          <span className="text-xs font-semibold uppercase tracking-wider text-mahogany">
            {viewMode === '3d' ? 'Interactive 3D Package Lab' : '2D Studio Inspection View'}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <Button
            size="sm"
            variant={side === 'front' ? 'primary' : 'secondary'}
            onClick={() => setSide('front')}
          >
            Front Label
          </Button>
          <Button
            size="sm"
            variant={side === 'back' ? 'primary' : 'secondary'}
            onClick={() => setSide('back')}
          >
            Back Label
          </Button>
          {viewMode === '3d' && (
            <Button
              size="sm"
              variant="outline"
              leftIcon={<RotateCcw className="h-3.5 w-3.5" />}
              onClick={() => {
                setSide('front');
                setResetTick((n) => n + 1);
              }}
            >
              Reset
            </Button>
          )}
          <Button
            size="sm"
            variant="ghost"
            leftIcon={
              viewMode === '3d' ? (
                <Smartphone className="h-3.5 w-3.5" />
              ) : (
                <Eye className="h-3.5 w-3.5" />
              )
            }
            onClick={() => setViewMode((v) => (v === '3d' ? '2d' : '3d'))}
          >
            {viewMode === '3d' ? '2D Studio View' : '3D Model'}
          </Button>
        </div>
      </div>

      {/* Interactive Stage */}
      {viewMode === '3d' ? (
        <div className="relative h-[380px] w-full bg-gradient-to-b from-ivory to-vanilla/90">
          <Canvas shadows camera={{ position: [0, 0.25, 3.6], fov: 38 }}>
            <ambientLight intensity={0.95} />
            <directionalLight
              position={[3.5, 4.5, 4]}
              intensity={1.25}
              color="#FFF6E6"
              castShadow
            />
            <pointLight position={[-3, 1.5, -2.5]} intensity={0.65} color="#FFB142" />
            <PackageMesh
              modelType={modelType}
              frontTex={frontTex}
              backTex={backTex}
              selectedZone={selectedZone}
              targetYaw={targetYaw}
            />
            <ContactShadows
              position={[0, -1.06, 0]}
              opacity={0.34}
              scale={4.8}
              blur={2.2}
              color="#35201D"
            />
            <OrbitControls
              ref={controlsRef}
              enablePan={false}
              minDistance={2.4}
              maxDistance={5.4}
              minPolarAngle={Math.PI / 5}
              maxPolarAngle={(Math.PI * 3) / 4}
            />
            <CameraRig resetTrigger={resetTick} controlsRef={controlsRef} />
          </Canvas>
          <div className="pointer-events-none absolute bottom-2.5 left-3 rounded bg-cream/85 px-2.5 py-1 text-[11px] text-mahogany/75 backdrop-blur-sm">
            Drag to rotate • Scroll to zoom • Click declarations to inspect label regions
          </div>
        </div>
      ) : (
        <div className="p-4">
          <ProductImageViewer
            productName={productName}
            frontImageUrl={frontImageUrl}
            backImageUrl={backImageUrl}
            activeSide={side}
            onSideChange={setSide}
            selectedZone={selectedZone}
          />
        </div>
      )}

      {/* Declaration Quick-Highlight Chips */}
      {declarationZones.length > 0 && onSelectField && (
        <div className="border-t border-sand bg-vanilla/45 px-4 py-3">
          <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-mahogany/75">
            Highlight Packaging Declaration on Model
          </p>
          <div className="flex flex-wrap gap-1.5">
            {declarationZones.map((zone) => {
              const active = selectedField === zone.field;
              return (
                <button
                  key={zone.field}
                  type="button"
                  onClick={() => onSelectField(zone.field)}
                  className={`inline-flex items-center gap-1.5 rounded border px-2.5 py-1 text-xs font-medium transition-colors ${
                    active
                      ? 'border-burntOrange bg-terracotta text-cream'
                      : 'border-sand bg-cream text-mahogany hover:border-burntOrange hover:bg-vanilla'
                  }`}
                >
                  <span
                    className={`h-2 w-2 rounded-full ${
                      zone.verified ? 'bg-status-compliant' : 'bg-status-violation'
                    }`}
                  />
                  <span>{zone.label}</span>
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
