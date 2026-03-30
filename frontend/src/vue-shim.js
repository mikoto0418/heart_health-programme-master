// Custom Vue shim to satisfy uni-app imports that expect injectHook/isInSSRComponentSetup
import * as runtime from 'vue/dist/vue.runtime.esm-bundler.js'
export * from 'vue/dist/vue.runtime.esm-bundler.js'
export default runtime

// Lightweight fallbacks
export const isInSSRComponentSetup = false
export function injectHook(type, hook, target, prepend = false) {
  // target 可能为空，直接返回避免报错
  if (!target) return
  const hooks = target[type] || (target[type] = [])
  prepend ? hooks.unshift(hook) : hooks.push(hook)
}
