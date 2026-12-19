import './global.css';

import { IBMPlexMono_400Regular } from '@expo-google-fonts/ibm-plex-mono';
import {
  IBMPlexSans_400Regular,
  IBMPlexSans_500Medium,
  IBMPlexSans_600SemiBold,
  IBMPlexSans_700Bold,
} from '@expo-google-fonts/ibm-plex-sans';
import {
  IBMPlexSansCondensed_600SemiBold,
  IBMPlexSansCondensed_700Bold,
} from '@expo-google-fonts/ibm-plex-sans-condensed';
import { useFonts } from 'expo-font';
import { StatusBar } from 'expo-status-bar';
import { Text, View } from 'react-native';

// Pantalla provisoria de la base: confirma que la app carga NativeWind con el tema
// de la dirección A y las fuentes IBM Plex. Se reemplaza en add-foreman-mobile-app.
export default function App() {
  const [fuentesListas] = useFonts({
    IBMPlexSans_400Regular,
    IBMPlexSans_500Medium,
    IBMPlexSans_600SemiBold,
    IBMPlexSans_700Bold,
    IBMPlexSansCondensed_600SemiBold,
    IBMPlexSansCondensed_700Bold,
    IBMPlexMono_400Regular,
  });

  if (!fuentesListas) {
    return null;
  }

  return (
    <View className="flex-1 justify-center bg-canvas p-6">
      {/* El capataz no ve estados de pago: el nombre visible de la app no dice "EDP". */}
      <Text className="font-condensed-bold text-3xl text-ink">Rito</Text>
      <Text className="mt-2 font-sans text-base text-ink-2">
        Tu amigo de obra. Aquí vas a informar el avance de tu cuadrilla.
      </Text>
      <Text className="mt-4 font-mono text-base text-ink-3">IWP-214 · Turno día</Text>
      <StatusBar style="dark" />
    </View>
  );
}
