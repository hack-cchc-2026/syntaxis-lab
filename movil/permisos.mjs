// Ajusta el proyecto Android generado:
// - permiso de cámara, para que el capataz saque fotos desde el chat (el micrófono, RECORD_AUDIO, lo declara el
//   plugin de reconocimiento de voz y llega al fusionar los manifiestos);
// - versión de la APK: versionName sale de frontend/package.json y versionCode del número de compilación
//   (RITO_BUILD, que en GitHub Actions es el número de ejecución del workflow).
import { readFileSync, writeFileSync } from 'node:fs'

const manifiesto = new URL('./android/app/src/main/AndroidManifest.xml', import.meta.url)
const xml = readFileSync(manifiesto, 'utf8')
const permiso = '<uses-permission android:name="android.permission.CAMERA" />'
if (!xml.includes(permiso)) writeFileSync(manifiesto, xml.replace('</manifest>', `    ${permiso}\n</manifest>`))

const { version } = JSON.parse(readFileSync(new URL('../frontend/package.json', import.meta.url), 'utf8'))
const build = Number.parseInt(process.env.RITO_BUILD, 10) || 1
const gradle = new URL('./android/app/build.gradle', import.meta.url)
const g = readFileSync(gradle, 'utf8')
  .replace(/versionCode \d+/, `versionCode ${build}`)
  .replace(/versionName "[^"]*"/, `versionName "${version}"`)
writeFileSync(gradle, g)
console.log(`APK versión ${version} (compilación ${build})`)
