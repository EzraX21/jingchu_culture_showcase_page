import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import type { ArtifactId } from '../data'

interface Museum3DProps {
  artifactId: ArtifactId
  autoRotate: boolean
  resetToken: number
}

function createArtifact(id: ArtifactId) {
  const group = new THREE.Group()

  if (id === 'porcelain') {
    const points = [
      [0.08, -1.5], [0.6, -1.5], [0.68, -1.4], [0.61, -1.18], [0.84, -0.88],
      [1.02, -0.4], [1.08, 0.08], [0.98, 0.52], [0.78, 0.86], [0.52, 1.12],
      [0.43, 1.43], [0.48, 1.68], [0.43, 1.74], [0.37, 1.68], [0.38, 1.43],
    ].map(([x, y]) => new THREE.Vector2(x, y))
    const glaze = new THREE.MeshPhysicalMaterial({
      color: '#62b7a2', metalness: 0.08, roughness: 0.2, clearcoat: 1,
      clearcoatRoughness: 0.13, side: THREE.DoubleSide,
    })
    group.add(new THREE.Mesh(new THREE.LatheGeometry(points, 64), glaze))
    const rim = new THREE.Mesh(new THREE.TorusGeometry(0.435, 0.035, 12, 64), glaze)
    rim.rotation.x = Math.PI / 2
    rim.position.y = 1.7
    group.add(rim)
    const lineMaterial = new THREE.MeshStandardMaterial({ color: '#9ad6bb', roughness: 0.35, metalness: 0.2 })
    ;[-1.36, -0.96, 0.87, 1.13].forEach((y, index) => {
      const radii = [0.64, 0.79, 0.75, 0.5]
      const ring = new THREE.Mesh(new THREE.TorusGeometry(radii[index], 0.014, 8, 64), lineMaterial)
      ring.rotation.x = Math.PI / 2
      ring.position.y = y
      group.add(ring)
    })
    for (let i = 0; i < 12; i += 1) {
      const petal = new THREE.Mesh(new THREE.TorusGeometry(0.23, 0.012, 6, 24, Math.PI), lineMaterial)
      const angle = (i / 12) * Math.PI * 2
      petal.position.set(Math.cos(angle) * 0.97, 0.22, Math.sin(angle) * 0.97)
      petal.rotation.set(Math.PI / 2, angle + Math.PI / 2, 0)
      petal.scale.set(1, 1.8, 1)
      group.add(petal)
    }
  } else if (id === 'bell') {
    const bronze = new THREE.MeshStandardMaterial({ color: '#8c7a3d', metalness: 0.78, roughness: 0.34 })
    const trim = new THREE.MeshStandardMaterial({ color: '#c3a65b', metalness: 0.85, roughness: 0.28 })
    const body = new THREE.Mesh(new THREE.CylinderGeometry(0.67, 1.03, 2.45, 32), bronze)
    body.scale.x = 0.82
    group.add(body)
    ;[-1.16, -0.75, 0.82, 1.13].forEach((y, index) => {
      const ring = new THREE.Mesh(new THREE.TorusGeometry(index % 2 ? 0.9 : 0.76, 0.045, 10, 48), trim)
      ring.rotation.x = Math.PI / 2
      ring.scale.x = 0.82
      ring.position.y = y
      group.add(ring)
    })
    for (let row = 0; row < 3; row += 1) {
      for (let col = 0; col < 12; col += 1) {
        const angle = (col / 12) * Math.PI * 2
        const radius = 0.84 - row * 0.045
        const stud = new THREE.Mesh(new THREE.SphereGeometry(0.085, 10, 8), trim)
        stud.position.set(Math.cos(angle) * radius * 0.82, -0.45 + row * 0.43, Math.sin(angle) * radius)
        group.add(stud)
      }
    }
    const handle = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.095, 12, 32, Math.PI), bronze)
    handle.position.y = 1.25
    group.add(handle)
    const crown = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.24, 0.38, 16), trim)
    crown.position.y = 1.34
    group.add(crown)
  } else {
    const red = new THREE.MeshPhysicalMaterial({ color: '#9d281e', roughness: 0.24, clearcoat: 1, clearcoatRoughness: 0.18, side: THREE.DoubleSide })
    const black = new THREE.MeshPhysicalMaterial({ color: '#160f0c', roughness: 0.2, clearcoat: 1 })
    const gold = new THREE.MeshStandardMaterial({ color: '#d8954f', metalness: 0.35, roughness: 0.38 })
    const points = [
      [0.05, -0.65], [0.55, -0.65], [0.76, -0.52], [0.96, -0.15], [1.13, 0.28],
      [1.18, 0.5], [1.1, 0.54], [1.04, 0.27], [0.86, -0.15], [0.58, -0.42], [0.05, -0.48],
    ].map(([x, y]) => new THREE.Vector2(x, y))
    const cup = new THREE.Mesh(new THREE.LatheGeometry(points, 64), red)
    cup.scale.z = 0.76
    group.add(cup)
    const inner = new THREE.Mesh(new THREE.CircleGeometry(0.86, 48), black)
    inner.rotation.x = -Math.PI / 2
    inner.scale.y = 0.76
    inner.position.y = 0.12
    group.add(inner)
    ;[-1, 1].forEach((side) => {
      const handle = new THREE.Mesh(new THREE.TorusGeometry(0.45, 0.1, 12, 40), red)
      handle.position.set(side * 1.24, 0.28, 0)
      handle.scale.set(1.15, 0.48, 0.65)
      group.add(handle)
      const cloud = new THREE.Mesh(new THREE.TorusGeometry(0.3, 0.018, 6, 32, Math.PI * 1.6), gold)
      cloud.position.set(side * 1.24, 0.28, 0.07)
      cloud.scale.set(1.15, 0.48, 0.65)
      group.add(cloud)
    })
    const rim = new THREE.Mesh(new THREE.TorusGeometry(1.14, 0.025, 8, 64), gold)
    rim.rotation.x = Math.PI / 2
    rim.scale.y = 0.76
    rim.position.y = 0.51
    group.add(rim)
    group.position.y = -0.15
  }
  return group
}

export default function Museum3D({ artifactId, autoRotate, resetToken }: Museum3DProps) {
  const mountRef = useRef<HTMLDivElement>(null)
  const autoRotateRef = useRef(autoRotate)
  const [failed, setFailed] = useState(false)

  useEffect(() => { autoRotateRef.current = autoRotate }, [autoRotate])

  useEffect(() => {
    const mount = mountRef.current
    if (!mount) return
    setFailed(false)
    let renderer: THREE.WebGLRenderer
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' })
    } catch {
      setFailed(true)
      return
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    renderer.setClearColor(0x000000, 0)
    renderer.toneMapping = THREE.ACESFilmicToneMapping
    renderer.toneMappingExposure = 1.15
    renderer.outputColorSpace = THREE.SRGBColorSpace
    renderer.domElement.setAttribute('aria-label', '可拖动旋转的数字文物三维模型')
    renderer.domElement.setAttribute('role', 'img')
    mount.appendChild(renderer.domElement)

    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 100)
    camera.position.set(0, 0.55, 6.4)
    camera.lookAt(0, 0, 0)

    scene.add(new THREE.HemisphereLight('#c8fff0', '#06201c', 2.2))
    const key = new THREE.DirectionalLight('#e6fff1', 5)
    key.position.set(3, 5, 4)
    scene.add(key)
    const fill = new THREE.PointLight('#38e6c0', 32, 12)
    fill.position.set(-3, 0.5, 3)
    scene.add(fill)
    const warm = new THREE.PointLight('#f5c47a', 24, 10)
    warm.position.set(3, -1, 2)
    scene.add(warm)

    const artifact = createArtifact(artifactId)
    artifact.rotation.y = -0.28
    scene.add(artifact)

    const pedestalMaterial = new THREE.MeshPhysicalMaterial({ color: '#0b302b', metalness: 0.55, roughness: 0.3, transparent: true, opacity: 0.92 })
    const pedestal = new THREE.Mesh(new THREE.CylinderGeometry(1.48, 1.65, 0.18, 8), pedestalMaterial)
    pedestal.position.y = -1.72
    scene.add(pedestal)
    const base = new THREE.Mesh(new THREE.CylinderGeometry(1.15, 1.48, 0.28, 8), pedestalMaterial)
    base.position.y = -1.92
    scene.add(base)
    const glowMaterial = new THREE.MeshBasicMaterial({ color: '#53e3c0', transparent: true, opacity: 0.72 })
    const glowRing = new THREE.Mesh(new THREE.TorusGeometry(1.51, 0.018, 8, 80), glowMaterial)
    glowRing.rotation.x = Math.PI / 2
    glowRing.position.y = -1.62
    scene.add(glowRing)
    const floorRing = new THREE.Mesh(new THREE.RingGeometry(1.8, 1.82, 80), new THREE.MeshBasicMaterial({ color: '#58bfa9', transparent: true, opacity: 0.35, side: THREE.DoubleSide }))
    floorRing.rotation.x = -Math.PI / 2
    floorRing.position.y = -2.08
    scene.add(floorRing)

    const particlePositions = new Float32Array(90 * 3)
    for (let i = 0; i < 90; i += 1) {
      particlePositions[i * 3] = (Math.random() - 0.5) * 8
      particlePositions[i * 3 + 1] = (Math.random() - 0.5) * 5
      particlePositions[i * 3 + 2] = (Math.random() - 0.5) * 4
    }
    const particleGeometry = new THREE.BufferGeometry()
    particleGeometry.setAttribute('position', new THREE.BufferAttribute(particlePositions, 3))
    const particles = new THREE.Points(particleGeometry, new THREE.PointsMaterial({ color: '#93efd0', size: 0.018, transparent: true, opacity: 0.55 }))
    scene.add(particles)

    let dragging = false
    let previousX = 0
    let previousY = 0
    const onPointerDown = (event: PointerEvent) => {
      dragging = true
      previousX = event.clientX
      previousY = event.clientY
      renderer.domElement.setPointerCapture(event.pointerId)
      renderer.domElement.classList.add('is-dragging')
    }
    const onPointerMove = (event: PointerEvent) => {
      if (!dragging) return
      artifact.rotation.y += (event.clientX - previousX) * 0.009
      artifact.rotation.x = THREE.MathUtils.clamp(artifact.rotation.x + (event.clientY - previousY) * 0.004, -0.22, 0.22)
      previousX = event.clientX
      previousY = event.clientY
    }
    const onPointerUp = () => {
      dragging = false
      renderer.domElement.classList.remove('is-dragging')
    }
    const onWheel = (event: WheelEvent) => {
      event.preventDefault()
      camera.position.z = THREE.MathUtils.clamp(camera.position.z + event.deltaY * 0.004, 4.2, 8.5)
    }
    renderer.domElement.addEventListener('pointerdown', onPointerDown)
    renderer.domElement.addEventListener('pointermove', onPointerMove)
    renderer.domElement.addEventListener('pointerup', onPointerUp)
    renderer.domElement.addEventListener('pointercancel', onPointerUp)
    renderer.domElement.addEventListener('wheel', onWheel, { passive: false })

    const resize = () => {
      const { width, height } = mount.getBoundingClientRect()
      if (!width || !height) return
      renderer.setSize(width, height, false)
      camera.aspect = width / height
      camera.updateProjectionMatrix()
    }
    const observer = new ResizeObserver(resize)
    observer.observe(mount)
    resize()

    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const clock = new THREE.Clock()
    renderer.setAnimationLoop(() => {
      const elapsed = clock.getElapsedTime()
      if (autoRotateRef.current && !dragging && !reduceMotion) artifact.rotation.y += 0.0025
      artifact.position.y = Math.sin(elapsed * 0.8) * (reduceMotion ? 0 : 0.035)
      glowMaterial.opacity = 0.58 + Math.sin(elapsed * 1.6) * 0.12
      particles.rotation.y = elapsed * 0.015
      renderer.render(scene, camera)
    })

    return () => {
      renderer.setAnimationLoop(null)
      observer.disconnect()
      renderer.domElement.removeEventListener('pointerdown', onPointerDown)
      renderer.domElement.removeEventListener('pointermove', onPointerMove)
      renderer.domElement.removeEventListener('pointerup', onPointerUp)
      renderer.domElement.removeEventListener('pointercancel', onPointerUp)
      renderer.domElement.removeEventListener('wheel', onWheel)
      scene.traverse((object) => {
        if (object instanceof THREE.Mesh || object instanceof THREE.Points) {
          object.geometry.dispose()
          const materials = Array.isArray(object.material) ? object.material : [object.material]
          materials.forEach((material) => material.dispose())
        }
      })
      renderer.dispose()
      renderer.domElement.remove()
    }
  }, [artifactId, resetToken])

  return (
    <div className="museum-canvas" ref={mountRef}>
      {failed && <div className="webgl-fallback">当前浏览器未启用 WebGL，仍可通过下方资料卡了解数字文物。</div>}
    </div>
  )
}
