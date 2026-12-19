// Notas de voz en los chats. Claude no recibe audio: la nota se transcribe en el mismo teléfono y a Rito le llega
// el texto. En el navegador se usa el dictado de Chrome (Web Speech API); en la app Android, el reconocedor de voz
// del sistema con el plugin de Capacitor. Donde se puede, además se graba el audio para escucharlo en el chat.
import { useEffect, useRef, useState } from 'react'

const NATIVA = Boolean(window.Capacitor?.isNativePlatform?.())
const SR = window.SpeechRecognition || window.webkitSpeechRecognition
const ANDROID = /Android/i.test(navigator.userAgent)

export const vozDisponible =
  NATIVA || Boolean(SR) || Boolean(navigator.mediaDevices?.getUserMedia && window.MediaRecorder)
export const vozTranscribe = NATIVA || Boolean(SR)

// Dictado en el navegador. Chrome corta tras un silencio: se reinicia mientras siga grabando.
function dictadoWeb(onTexto) {
  let final = '',
    vivo = true
  const sr = new SR()
  sr.lang = 'es-CL'
  sr.continuous = true
  sr.interimResults = true
  sr.onresult = (e) => {
    let parcial = ''
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const t = e.results[i][0].transcript
      if (e.results[i].isFinal) final += (final ? ' ' : '') + t.trim()
      else parcial += t
    }
    onTexto(`${final} ${parcial}`.trim())
  }
  sr.onend = () => {
    if (vivo)
      try {
        sr.start()
      } catch {
        /* ya partió */
      }
  }
  sr.onerror = (e) => {
    if (e.error === 'not-allowed' || e.error === 'service-not-allowed') vivo = false
  }
  sr.start()
  return {
    parar: () =>
      new Promise((r) => {
        vivo = false
        sr.onend = () => r(final)
        try {
          sr.stop()
        } catch {
          r(final)
        }
        setTimeout(() => r(final), 1500)
      }),
    texto: () => final,
  }
}

// Dictado en la app Android con el reconocedor del sistema
async function dictadoNativo(onTexto) {
  const { SpeechRecognition } = await import('@capacitor-community/speech-recognition')
  const p = await SpeechRecognition.requestPermissions()
  if (p.speechRecognition !== 'granted') throw new Error('Sin permiso de micrófono. Actívalo en los ajustes de la app.')
  const { available } = await SpeechRecognition.available()
  if (!available) throw new Error('Este teléfono no tiene reconocimiento de voz. Escribe el mensaje.')
  let previo = '',
    actual = '',
    vivo = true
  const empezar = () =>
    SpeechRecognition.start({ language: 'es-CL', partialResults: true, popup: false, maxResults: 1 }).catch(() => {})
  await SpeechRecognition.removeAllListeners()
  await SpeechRecognition.addListener('partialResults', (d) => {
    actual = d.matches?.[0] || actual
    onTexto(`${previo} ${actual}`.trim())
  })
  await SpeechRecognition.addListener('listeningState', (d) => {
    if (d.status !== 'stopped') return
    previo = `${previo} ${actual}`.trim()
    actual = ''
    if (vivo) empezar()
  })
  empezar()
  return {
    parar: async () => {
      vivo = false
      await SpeechRecognition.stop().catch(() => {})
      await SpeechRecognition.removeAllListeners()
      return `${previo} ${actual}`.trim()
    },
    texto: () => `${previo} ${actual}`.trim(),
  }
}

async function grabadora() {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
  const rec = new MediaRecorder(stream)
  const partes = []
  rec.ondataavailable = (e) => e.data.size && partes.push(e.data)
  rec.start()
  return {
    parar: () =>
      new Promise((r) => {
        rec.onstop = () => {
          stream.getTracks().forEach((t) => t.stop())
          r(partes.length ? URL.createObjectURL(new Blob(partes, { type: rec.mimeType || 'audio/webm' })) : '')
        }
        rec.stop()
      }),
  }
}

// Hook: grabar() empieza; terminar() devuelve { texto, segundos, url }; cancelar() descarta.
export function useNotaDeVoz() {
  const [grabando, setGrabando] = useState(null) // { inicio, texto }
  const [error, setError] = useState('')
  const [, tic] = useState(0)
  const ref = useRef(null)
  useEffect(() => {
    if (!grabando) return
    const t = setInterval(() => tic((x) => x + 1), 500)
    return () => clearInterval(t)
  }, [grabando])
  useEffect(
    () => () => {
      ref.current?.cancelar?.()
    },
    [],
  )

  const grabar = async () => {
    setError('')
    const onTexto = (texto) => setGrabando((g) => g && { ...g, texto })
    try {
      const d = NATIVA ? await dictadoNativo(onTexto) : SR ? dictadoWeb(onTexto) : null
      // En Android el dictado de Chrome ocupa el micrófono: ahí solo se transcribe, sin guardar el audio
      let g = null
      if (!NATIVA && !(SR && ANDROID)) g = await grabadora().catch(() => null)
      if (!d && !g) throw new Error('No pude usar el micrófono. Revisa el permiso del navegador.')
      ref.current = {
        d,
        g,
        cancelar: () => {
          d?.parar()
          g?.parar()
        },
      }
      setGrabando({ inicio: Date.now(), texto: '' })
    } catch (e) {
      setError(e.message || 'No pude usar el micrófono.')
    }
  }
  const terminar = async () => {
    const r = ref.current,
      g = grabando
    ref.current = null
    setGrabando(null)
    if (!r || !g) return null
    const [texto, url] = await Promise.all([r.d ? r.d.parar() : '', r.g ? r.g.parar() : ''])
    const segundos = Math.max(1, Math.round((Date.now() - g.inicio) / 1000))
    return { texto: (texto || g.texto || '').trim(), segundos, url }
  }
  const cancelar = () => {
    ref.current?.cancelar()
    ref.current = null
    setGrabando(null)
  }
  const segundos = grabando ? Math.floor((Date.now() - grabando.inicio) / 1000) : 0
  return {
    grabando: Boolean(grabando),
    parcial: grabando?.texto || '',
    segundos,
    error,
    setError,
    grabar,
    terminar,
    cancelar,
  }
}

export const reloj = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
