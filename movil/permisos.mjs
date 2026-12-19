// Agrega el permiso de cámara al proyecto Android generado, para que el capataz saque fotos desde el chat.
import { readFileSync, writeFileSync } from 'node:fs'

const archivo = new URL('./android/app/src/main/AndroidManifest.xml', import.meta.url)
const xml = readFileSync(archivo, 'utf8')
const permiso = '<uses-permission android:name="android.permission.CAMERA" />'
if (!xml.includes(permiso)) writeFileSync(archivo, xml.replace('</manifest>', `    ${permiso}\n</manifest>`))
