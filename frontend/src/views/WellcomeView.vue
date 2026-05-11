<template>
  <div class="relative w-full h-screen overflow-hidden">
    <!-- 动态渐变背景 -->
    <div class="fixed inset-0 z-0" style="background-color: rgba(240, 240, 240, 5);"></div>
    <!-- 第一层：背景后粒子（z-index: -1，在黑色背景后面） -->
    <div class="fixed inset-0 z-[-1] pointer-events-none">
      <div v-for="(particle, index) in backParticles" :key="`back-${index}`"
        class="absolute"
        :class="particle.animationClass"
        :style="{
          top: particle.top,
          left: particle.left,
          width: particle.size,
          height: particle.size,
          backgroundColor: particle.color,
          opacity: particle.opacity,
          animationDelay: particle.delay,
          transform: particle.rotate,
          clipPath: particle.clipPath,
          borderRadius: particle.borderRadius
        }"
      ></div>
    </div>
    <!-- 第二层：中间层粒子（z-index: 10，在背景上面，内容下面） -->
    <div class="fixed inset-0 z-10 pointer-events-none">
      <div v-for="(particle, index) in midParticles" :key="`mid-${index}`"
        class="absolute"
        :class="particle.animationClass"
        :style="{
          top: particle.top,
          left: particle.left,
          width: particle.size,
          height: particle.size,
          backgroundColor: particle.color,
          opacity: particle.opacity,
          animationDelay: particle.delay,
          transform: particle.rotate,
          clipPath: particle.clipPath,
          borderRadius: particle.borderRadius
        }"
      ></div>
    </div>
    <!-- 第三层：前景层粒子（z-index: 30，在内容前面） -->
    <div class="fixed inset-0 z-30 pointer-events-none">
      <div v-for="(particle, index) in frontParticles" :key="`front-${index}`"
        class="absolute"
        :class="particle.animationClass"
        :style="{
          top: particle.top,
          left: particle.left,
          width: particle.size,
          height: particle.size,
          backgroundColor: particle.color,
          opacity: particle.opacity,
          animationDelay: particle.delay,
          transform: particle.rotate,
          clipPath: particle.clipPath,
          borderRadius: particle.borderRadius
        }"
      ></div>
    </div>
    <!-- 主内容层 -->
    <div class="absolute inset-0 flex items-center justify-center z-20">
      <div class="backdrop-blur-lg rounded-xl p-8 shadow-3x1 max-w-2xl w-full mx-4 min-h-[600px] flex flex-col items-center justify-center" style="background-color: rgba(255, 255, 255, .2); backdrop-filter: blur(20px);">
        <!-- 欢迎标题 -->
        <div class="text-center mb-8">
          <h1 class="text-5xl md:text-7xl lg:text-8xl font-black text-black/90 mb-4 drop-shadow-2xl">
            <span v-for="(char, index) in 'WELCOME'" :key="index" class="inline-block animate-float" :style="{ animationDelay: `${index * 0.1}s` }">
              {{ char }}
            </span>
          </h1>
          <!-- 打字机副标题 -->
          <div class="flex justify-center">
            <p class="text-xl md:text-2xl lg:text-2xl text-black/90 font-light typing-text" style="margin: 10px auto;">
              基于Vue3 + Flask + ARIMA的超市饮料销售预测系统
            </p>
          </div>
        </div>
        <!-- 脉冲按钮 -->
        <div class="flex flex-col sm:flex-row gap-4 mt-8">
          <Transition name="page" mode="out-in">
              <button @click="enterSystem" class="px-8 py-4 text-black font-bold text-lg rounded-full shadow-2xl hover:shadow-3xl transform hover:scale-105 transition-all duration-300 animate-glow" style="width: 300px;color: #000;border: 0..9px solid #000;letter-spacing: 2px;">
                  进入系统
              </button>
          </Transition>
        </div>
        <!-- 底部装饰线 -->
        <div class="absolute bottom-10 left-1/2 transform -translate-x-1/2 w-32 h-1 bg-gradient-to-r from-transparent via-white to-transparent animate-pulse"></div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

// 跳转到首页
const enterSystem = () => {
  router.push('/home')
}

// 生成随机粒子
const generateParticles = (count, isBack = false, isFront = false) => {
  const particles = []
  const colors = ['#fff', '#ff6b6b', '#4ecdc4', '#45b7d1', '#96ceb4', '#ffeaa7', '#dfe6e9', '#a29bfe', '#fd79a8', '#00b894']
  const animations = ['animate-float', 'animate-float-reverse', 'animate-pulse-scale', 'animate-spin-slow']
  const shapes = ['circle', 'square', 'triangle', 'irregular1', 'irregular2', 'irregular3']
  
  for (let i = 0; i < count; i++) {
    const shape = shapes[Math.floor(Math.random() * shapes.length)]
    let clipPath = 'none'
    let borderRadius = '0'
    
    // 根据形状设置裁剪路径
    switch (shape) {
      case 'circle':
        borderRadius = '50%'
        break
      case 'square':
        borderRadius = '0'
        break
      case 'triangle':
        clipPath = 'polygon(50% 0%, 0% 100%, 100% 100%)'
        break
      case 'irregular1':
        clipPath = 'polygon(20% 0%, 0% 20%, 30% 50%, 0% 80%, 20% 100%, 50% 70%, 80% 100%, 100% 80%, 70% 50%, 100% 20%, 80% 0%, 50% 30%)'
        break
      case 'irregular2':
        clipPath = 'polygon(50% 0%, 61% 35%, 98% 35%, 68% 57%, 79% 91%, 50% 70%, 21% 91%, 32% 57%, 2% 35%, 39% 35%)'
        break
      case 'irregular3':
        clipPath = 'polygon(0% 15%, 15% 15%, 15% 0%, 85% 0%, 85% 15%, 100% 15%, 100% 85%, 85% 85%, 85% 100%, 15% 100%, 15% 85%, 0% 85%)'
        break
    }
    
    particles.push({
      top: `${Math.random() * 100}%`,
      left: `${Math.random() * 100}%`,
      size: `${Math.random() * (isBack ? 100 : isFront ? 30 : 50) + (isBack ? 30 : isFront ? 5 : 15)}px`,
      color: colors[Math.floor(Math.random() * colors.length)],
      opacity: Math.random() * (isBack ? 0.12 : isFront ? 0.2 : 0.25) + (isBack ? 0.03 : isFront ? 0.05 : 0.08),
      delay: `${Math.random() * 5}s`,
      rotate: `rotate(${Math.random() * 360}deg)`,
      animationClass: animations[Math.floor(Math.random() * animations.length)],
      clipPath: clipPath,
      borderRadius: borderRadius,
      // 随机移动速度
      vx: (Math.random() - 0.01) * (isBack ? 0.01 : isFront ? 0.01 : 0.01),
      vy: (Math.random() - 0.01) * (isBack ? 0.01 : isFront ? 0.01 : 0.01)
    })
  }
  return particles
}

// 生成三层粒子：背景50个，中间30个，前景20个
const backParticles = ref(generateParticles(50, true, false))
const midParticles = ref(generateParticles(30, false, false))
const frontParticles = ref(generateParticles(20, false, true))

// 动画帧ID，用于清理
let animationId = null

// 粒子随机移动 + 边界反弹
const animateParticles = () => {
  // 背景层粒子（最慢）
  backParticles.value = backParticles.value.map(p => {
    let newTop = parseFloat(p.top) + p.vy
    let newLeft = parseFloat(p.left) + p.vx
    let newVx = p.vx
    let newVy = p.vy

    // 碰到边界反弹
    if (newTop <= 0 || newTop >= 100) {
      newVy = -newVy
      newTop = Math.max(0, Math.min(100, newTop))
    }
    if (newLeft <= 0 || newLeft >= 100) {
      newVx = -newVx
      newLeft = Math.max(0, Math.min(100, newLeft))
    }

    return { ...p, top: `${newTop}%`, left: `${newLeft}%`, vx: newVx, vy: newVy }
  })

  // 中间层粒子
  midParticles.value = midParticles.value.map(p => {
    let newTop = parseFloat(p.top) + p.vy
    let newLeft = parseFloat(p.left) + p.vx
    let newVx = p.vx
    let newVy = p.vy

    if (newTop <= 0 || newTop >= 100) {
      newVy = -newVy
      newTop = Math.max(0, Math.min(100, newTop))
    }
    if (newLeft <= 0 || newLeft >= 100) {
      newVx = -newVx
      newLeft = Math.max(0, Math.min(100, newLeft))
    }

    return { ...p, top: `${newTop}%`, left: `${newLeft}%`, vx: newVx, vy: newVy }
  })

  // 前景层粒子（最快）
  frontParticles.value = frontParticles.value.map(p => {
    let newTop = parseFloat(p.top) + p.vy
    let newLeft = parseFloat(p.left) + p.vx
    let newVx = p.vx
    let newVy = p.vy

    if (newTop <= 0 || newTop >= 100) {
      newVy = -newVy
      newTop = Math.max(0, Math.min(100, newTop))
    }
    if (newLeft <= 0 || newLeft >= 100) {
      newVx = -newVx
      newLeft = Math.max(0, Math.min(100, newLeft))
    }

    return { ...p, top: `${newTop}%`, left: `${newLeft}%`, vx: newVx, vy: newVy }
  })

  // 继续下一帧
  animationId = requestAnimationFrame(animateParticles)
}

// 鼠标跟随效果
const handleMouseMove = (e) => {
  const allParticles = document.querySelectorAll('.pointer-events-none div')
  allParticles.forEach((particle, index) => {
    const speed = (index + 1) * 0.012
    const x = (window.innerWidth - e.pageX * speed) / 150
    const y = (window.innerHeight - e.pageY * speed) / 150
    // 保留粒子自身的旋转
    const rotate = particle.style.transform.match(/rotate\([^)]+\)/)?.[0] || ''
    particle.style.transform = `translateX(${x}px) translateY(${y}px) ${rotate}`
  })
}

onMounted(() => {
  document.addEventListener('mousemove', handleMouseMove)
  // 启动粒子动画
  animateParticles()
})

onUnmounted(() => {
  document.removeEventListener('mousemove', handleMouseMove)
  // 清理动画循环，防止内存泄漏
  if (animationId) {
    cancelAnimationFrame(animationId)
  }
})
</script>

<style scoped>
/* 自定义超炫动画 */
@keyframes gradient-bg {
  0% { background-position: 0% 50%; }
  50% { background-position: 100% 50%; }
  100% { background-position: 0% 50%; }
}

@keyframes float {
  0%, 100% { transform: translateY(0px) rotate(0deg); }
  50% { transform: translateY(-20px) rotate(10deg); }
}

@keyframes float-reverse {
  0%, 100% { transform: translateY(0px) rotate(0deg); }
  50% { transform: translateY(20px) rotate(-10deg); }
}

@keyframes spin-slow {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

@keyframes pulse-scale {
  0%, 100% { transform: scale(1); opacity: 0.8; }
  50% { transform: scale(1.2); opacity: 1; }
}

@keyframes typing {
  from { width: 0; }
  to { width: 100%; }
}

@keyframes blink-caret {
  from, to { border-color: transparent; }
  50% { border-color: #fff; }
}

@keyframes glow {
  0%, 100% { box-shadow: 0 0 20px rgba(255, 255, 255, 0.3); }
  50% { box-shadow: 0 0 40px rgba(255, 255, 255, 0.6), 0 0 60px rgba(168, 85, 247, 0.4); }
}

/* 动画类 */
.animate-gradient-bg {
  background-size: 400% 400%;
  animation: gradient-bg 15s ease infinite;
}

.animate-float {
  animation: float 6s ease-in-out infinite;
}

.animate-float-reverse {
  animation: float-reverse 5s ease-in-out infinite;
}

.animate-spin-slow {
  animation: spin-slow 20s linear infinite;
}

.animate-pulse-scale {
  animation: pulse-scale 3s ease-in-out infinite;
}

.animate-glow {
  animation: glow 2s ease-in-out infinite;
}

.typing-text {
  overflow: hidden;
  white-space: nowrap;
  border-right: 3px solid #000;
  animation: typing 3.5s steps(40, end), blink-caret 0.75s step-end infinite;
}

.page-enter-active {
    transition: opacity .3s ease, transform 1.5s ease;
}
.page-enter-from {
  opacity: 0;
  transform: rotateX(-90deg) scale(2);
}
.page-enter-to {
  opacity: 1;
  transform: rotateX(0) scale(1);
}
</style>