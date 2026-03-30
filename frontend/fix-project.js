import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

// 创建缺失的目录
const dirs = [
  'src/pages/emotion',
  'src/pages/knowledge', 
  'src/pages/emergency',
  'src/pages/admin',
  'src/pages/register',
  'src/stores',
  'src/api',
  'src/utils'
]

dirs.forEach(dir => {
  const dirPath = path.join(__dirname, dir)
  if (!fs.existsSync(dirPath)) {
    fs.mkdirSync(dirPath, { recursive: true })
    console.log(`创建目录: ${dir}`)
  }
})

console.log('项目结构修复完成！')
