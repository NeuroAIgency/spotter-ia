using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using GameReaderCommon;
using SimHub.Plugins;

namespace SpotterIA
{
    [PluginName("Spotter IA")]
    [PluginDescription("Ingeniero de pista y spotter con IA: habla, escucha y calcula la estrategia")]
    [PluginAuthor("Iván")]
    public class SpotterPlugin : IPlugin, IDataPlugin, IWPFSettingsV2
    {
        public PluginManager PluginManager { get; set; }

        public string LeftMenuTitle { get { return "Spotter IA"; } }

        public ImageSource PictureIcon
        {
            get
            {
                using (var datos = typeof(SpotterPlugin).Assembly.GetManifestResourceStream("icono.png"))
                {
                    var icono = new BitmapImage();
                    icono.BeginInit();
                    icono.CacheOption = BitmapCacheOption.OnLoad;
                    icono.StreamSource = datos;
                    icono.EndInit();
                    icono.Freeze();
                    return icono;
                }
            }
        }

        public void Init(PluginManager pluginManager)
        {
            Motor.Anotar = texto => SimHub.Logging.Current.Info("Spotter IA: " + texto);
            Motor.Asegurar();
            this.AttachDelegate("Estado", () => Motor.Dato("Estado"));
            this.AttachDelegate("Datos", () => Motor.Dato("Datos"));
            this.AttachDelegate("UltimaFrase", () => Motor.Dato("UltimaFrase"));
            this.AttachDelegate("HayQueParar", () => Motor.Numero("HayQueParar"));
            this.AttachDelegate("VueltaDeParada", () => Motor.Numero("VueltaDeParada"));
            this.AttachDelegate("Repostar", () => Motor.Numero("Repostar"));
            this.AttachDelegate("Volumen", () => Motor.Numero("Volumen"));
            this.AttachDelegate("Record", () => Motor.Dato("Record"));
            this.AttachDelegate("ParadaPuesta", () => Motor.Dato("ParadaPuesta"));
            foreach (string dato in new[] { "ReglajePropuesto", "MejorReglaje", "Plan", "Curva", "DondePierdes", "Plan1", "Plan2", "Plan3", "Plan4", "RallyNota", "RallySimbolo", "RallySiguiente" })
            {
                string cual = dato;
                this.AttachDelegate(cual, () => Motor.Dato(cual));
            }
            foreach (string dato in new[] { "PuestoConGomas", "PuestoSinGomas", "EntrenadorActivo", "AvisosActivos", "NoMolestarActivo", "ParadaAutomatica", "EsquemaAqui", "EsquemaALaVista", "PaginaPedida", "RallyMetros" })
            {
                string cual = dato;
                this.AttachDelegate(cual, () => Motor.Numero(cual));
            }
            // Los datos inventados del modo de prueba, para verlo en la pantalla de verdad sin abrir un juego.
            foreach (string dato in new[] { "ABSActive", "ABSLevel", "AirTemperature", "AllTimeBestLiveDeltaSeconds", "BestLapTime", "BrakeBias", "BrakeTemperatureFrontLeft", "BrakeTemperatureFrontRight", "BrakeTemperatureRearLeft", "BrakeTemperatureRearRight", "CarDamagesMax", "CarSettings_MaxRPM", "CarSettings_RPMRedLineReached", "CurrentLap", "CurrentLapTime", "DRSEnabled", "ERSPercent", "EngineIgnitionOn", "EngineMap", "EstimatedLapTime", "Flag_Black", "Flag_Blue", "Flag_Checkered", "Flag_Orange", "Flag_Yellow", "Fuel", "FuelPercent", "Fuel_LitersPerLap", "Fuel_RemainingLaps", "Gear", "LastLapTime", "MaxSpeedLocal", "OilPressure", "OilTemperature", "OpponentsCount", "PitLimiterOn", "Position", "RemainingLaps", "RoadTemperature", "Rpms", "Sector1BestTime", "Sector1LastLapTime", "Sector2BestTime", "Sector2LastLapTime", "Sector3BestTime", "Sector3LastLapTime", "SessionBestLiveDeltaSeconds", "SessionTimeLeft", "SpeedLocal", "SpeedLocalUnit", "SpotterCarLeft", "SpotterCarRight", "TCActive", "TCLevel", "TotalLaps", "TrackPositionPercent", "TurboBar", "TyrePressureFrontLeft", "TyrePressureFrontRight", "TyrePressureRearLeft", "TyrePressureRearRight", "TyreTemperatureFrontLeft", "TyreTemperatureFrontRight", "TyreTemperatureRearLeft", "TyreTemperatureRearRight", "TyreWearFrontLeft", "TyreWearFrontRight", "TyreWearRearLeft", "TyreWearRearRight", "WaterTemperature" })
            {
                string cual = dato;
                this.AttachDelegate("T_" + cual, () => Motor.DePrueba(cual));
            }
            foreach (string nota in new[] { "Nota", "NotaRitmo", "NotaConsistencia", "NotaFrenada", "NotaNeumaticos", "NotaDefensa", "NotaAdelantamientos" })
            {
                string cual = nota;
                this.AttachDelegate(cual, () => Motor.Numero(cual));
            }

            this.AddAction("Hablar", (manager, boton) => Motor.Boton("hablar", true), (manager, boton) => Motor.Boton("hablar", false));
            // Un botón de dashboard no avisa de cuándo se suelta: un toque abre la radio y el siguiente la cierra.
            Accion("HablarUnToque", "hablar");
            Accion("SubirVoz", "volumen_mas");
            Accion("BajarVoz", "volumen_menos");
            Accion("Callar", "callar");
            Accion("Repetir", "repetir");
            Accion("NoMolestar", "silencio");
            Accion("AvisosSpotter", "avisos");
            Accion("Gasolina", "gasolina");
            Accion("Neumaticos", "neumaticos");
            Accion("Rivales", "rivales");
            Accion("Estrategia", "estrategia");
            Accion("ParteDeCarrera", "parte");
            Accion("PonParadaDelPlan", "parada_poner");
            Accion("ParadaConGomas", "parada_gomas");
            Accion("ParadaSinGomas", "parada_sin_gomas");
            Accion("ParadaLitroMas", "litros_mas");
            Accion("ParadaLitroMenos", "litros_menos");
            Accion("EnQuePuestoSalgo", "puesto_salida");
            Accion("QuienPreparaLaParada", "parada_modo");
            Accion("Entrenador", "entrenador");
            Accion("DondePierdoTiempo", "conduccion");
            Accion("CuentaAtras", "cuenta");
            Accion("DictarNotas", "dictar");
            Accion("ChatPerdona", "chat_perdon");
            Accion("ChatGracias", "chat_gracias");
            Accion("ChatPuedesPasar", "chat_pasa");
            Accion("ChatEntroEnBoxes", "chat_boxes");
            Accion("QueLeToco", "setup");
            Accion("CrearReglaje", "setup_crear");
            Accion("AplicarReglaje", "setup_aplicar");
            Accion("DeshacerReglaje", "setup_deshacer");
            Accion("MejorReglajeAqui", "setup_mejor");
            Accion("QuienAjusta", "setup_modo");
            Accion("GuardarClip", "clip");
            Accion("GuardarCaja", "caja");
            Accion("VerEsquema", "paradas");
            Accion("OcultarEsquema", "ocultar_paradas");
            for (int plan = 1; plan <= 4; plan++) Accion("ElegirPlan" + plan, "elegir_plan" + plan);
        }

        private void Accion(string nombre, string accion)
        {
            this.AddAction(nombre, (manager, boton) => Motor.Boton(accion, true));
        }

        // SimHub también llama aquí al cambiar de juego: el motor sigue y se apaga solo cuando se cierra SimHub.
        public void End(PluginManager pluginManager)
        {
        }

        public void DataUpdate(PluginManager pluginManager, ref GameData data)
        {
        }

        public Control GetWPFSettingsControl(PluginManager pluginManager)
        {
            return new Pantalla();
        }
    }
}
