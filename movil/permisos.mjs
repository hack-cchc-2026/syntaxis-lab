// Agrega el permiso de cámara al proyecto Android generado, para que el capataz saque fotos desde el chat.
// El micrófono (RECORD_AUDIO) lo declara el plugin de reconocimiento de voz y llega al fusionar los manifiestos.
import { readFileSync, writeFileSync } from 'node:fs'

const archivo = new URL('./android/app/src/main/AndroidManifest.xml', import.meta.url)
const xml = readFileSync(archivo, 'utf8')
const permiso = '<uses-permission android:name="android.permission.CAMERA" />'
if (!xml.includes(permiso)) writeFileSync(archivo, xml.replace('</manifest>', `    ${permiso}\n</manifest>`))
