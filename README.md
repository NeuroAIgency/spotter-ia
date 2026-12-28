![Spotter IA](marca/logo.png)

Un ingeniero de pista que habla, escucha y conoce tu carrera. Funciona dentro de SimHub, en Windows, con Assetto Corsa, iRacing, Le Mans Ultimate, Automobilista 2 y RaceRoom. En rally, con EA WRC, Dirt Rally, Richard Burns Rally y otros: lo detecta solo y sigue el tramo.

**[Ver la web y oírlo hablar](https://spotter-ia.github.io/)**

![La bola: escucha, piensa y se convierte en su voz](bola.png)

## Qué hace

- **Spotter:** coches a los lados, banderas y limitador, al instante.
- **Ingeniero:** le hablas con un botón del volante y contesta por radio. Lleva la gasolina, la estrategia y los rivales, y al acabar te hace un informe.
- **Coche:** analiza cómo conduces, te corrige curva a curva y propone reglajes. En Assetto Corsa los pone él.
- **Rally:** te sigue de la salida a la meta, te compara con tu mejor pasada y te dice en qué kilómetro pierdes.
- **Equipo:** diseña tu skin con tus colores, logos, textos y QR, la ves en 3D y la crea en cualquier coche de Assetto Corsa. Si estás en pista, se la pone al momento.
- **Boxes:** cambia la parada en Assetto Corsa, iRacing y Le Mans Ultimate.
- **Dash Studio:** piezas y botones para tus propios dashboards de SimHub.

Habla y entiende español, inglés, portugués, francés, italiano y alemán.

## Qué necesitas

- Windows 10 u 11 y SimHub.
- Una cuenta de ChatGPT. Vale la gratuita: en nuestras pruebas da para unas 3.000 consultas al mes, aunque OpenAI puede cambiar el límite. No usa API de pago.
- Para los reglajes automáticos en Assetto Corsa, Custom Shaders Patch.

## Instalar

1. Baja [SpotterIA.zip](https://github.com/NeuroAIgency/spotter-ia/releases/latest/download/SpotterIA.zip).
2. Botón derecho, «Extraer todo». No lo abras desde dentro del ZIP.
3. Abre `INSTALAR.bat` y sigue los pasos. La primera vez tarda de 10 a 20 minutos.

Las instrucciones completas están en `INSTRUCCIONES.txt`, dentro del ZIP.

Después se actualiza solo: baja las versiones nuevas sin que estés en pista y las instala al abrir SimHub. Si una no arranca, vuelve a la anterior. Se puede desactivar en la pestaña Revisión.

## Privacidad

Si envías un fallo o una idea desde Revisión, llega a un buzón privado con el informe técnico, si lo dejas marcado.

La voz se procesa en tu PC. Lo que preguntas, junto con los datos de la carrera, se envía a ChatGPT a través de tu cuenta. Tu historial y tus voces no salen de tu PC.

## Carpetas

| Carpeta | Qué es |
|---|---|
| `prueba/` | El programa: motor en Python y pantalla web |
| `plugin/` | El plugin de SimHub |
| `piezas/` | Los componentes para Dash Studio |
| `assettocorsa/` | La app para Assetto Corsa |
| `idiomas/` | Las traducciones y cómo se montan |
| `marca/` | El logo y el programa que lo dibuja |
| `instalador/` | El instalador, las instrucciones y los plugins compilados |

Para compilar `plugin/` y `piezas/` hace falta tener SimHub: `dotnet build -p:SimHub="ruta de SimHub"`. Para publicar una versión, `./publicar.sh`.
