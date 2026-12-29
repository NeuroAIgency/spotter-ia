using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;

namespace SpotterIA
{
    /// <summary>
    /// Arranca y vigila el programa que habla y escucha. Es estático porque SimHub
    /// vuelve a crear los plugins cada vez que se cambia de juego.
    /// </summary>
    internal static class Motor
    {
        internal static string Raiz = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "SpotterIA");
        internal static string Python = Path.Combine(Raiz, "entorno", "Scripts", "pythonw.exe");
        internal static Action<string> Anotar = delegate { };

        private static readonly object Cerrojo = new object();
        private static readonly string Token = Guid.NewGuid().ToString("N") + Guid.NewGuid().ToString("N");
        private static readonly BlockingCollection<string> Pulsaciones = new BlockingCollection<string>();
        private static Dictionary<string, string> datos = new Dictionary<string, string>();
        private static bool arrancado;
        private static Process proceso;
        private static volatile int puerto;
        private static volatile string mensaje = "Arrancando el spotter...";

        /// <summary>Dirección de la pantalla, o null si el motor todavía no está listo.</summary>
        internal static string Url
        {
            get { return puerto == 0 ? null : "http://127.0.0.1:" + puerto + "/?t=" + Token; }
        }

        internal static string Mensaje { get { return mensaje; } }

        private static string Ficha { get { return Path.Combine(Raiz, "motor.txt"); } }
        private static string FichaActualizar { get { return Path.Combine(Raiz, "actualizar_ya.txt"); } }
        private static string FichaMensaje { get { return Path.Combine(Raiz, "actualizando.txt"); } }
        private static string FichaError { get { return Path.Combine(Raiz, "motor_error.txt"); } }

        internal static string Dato(string nombre)
        {
            string valor;
            return datos.TryGetValue(nombre, out valor) ? valor : "";
        }

        internal static int Numero(string nombre)
        {
            int valor;
            return int.TryParse(Dato(nombre), out valor) ? valor : 0;
        }

        /// <summary>Un dato del modo de prueba, con el mismo tipo que le daría SimHub. Null si no está en marcha.</summary>
        internal static object DePrueba(string nombre)
        {
            string valor = Dato("T_" + nombre);
            if (valor.Length == 0) return null;
            double numero;
            if (nombre == "Gear" || !double.TryParse(valor, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out numero)) return valor;
            if (nombre.EndsWith("Time") || nombre.EndsWith("TimeLeft")) return TimeSpan.FromSeconds(numero);
            return numero;
        }

        internal static void Asegurar()
        {
            lock (Cerrojo)
            {
                if (arrancado) return;
                arrancado = true;
            }
            new Thread(Vigilar) { IsBackground = true, Name = "SpotterIA" }.Start();
            new Thread(EnviarPulsaciones) { IsBackground = true, Name = "SpotterIA boton" }.Start();
        }

        internal static void Boton(string accion, bool pulsado)
        {
            Pulsaciones.Add("{\"accion\": \"" + accion + "\", \"que\": \"" + (pulsado ? "pulsar" : "soltar") + "\"}");
        }

        private static void EnviarPulsaciones()
        {
            foreach (string orden in Pulsaciones.GetConsumingEnumerable())
            {
                if (puerto == 0) continue;
                try { Pedir("/api/boton", orden); }
                catch (Exception e) { Anotar("botón: " + e.Message); }
            }
        }

        private static void Vigilar()
        {
            int fallos = 0;
            DateTime inicio = DateTime.MinValue;
            while (true)
            {
                try
                {
                    if (proceso == null || proceso.HasExited)
                    {
                        puerto = 0;
                        // Se ha cerrado a propósito para instalar una versión nueva: ni es un fallo ni hay que esperar.
                        bool actualiza = File.Exists(FichaActualizar);
                        if (actualiza) File.Delete(FichaActualizar);
                        if (proceso != null && !actualiza)
                        {
                            // Un motor que aguantó un buen rato no cuenta como fallo de arranque.
                            fallos = DateTime.UtcNow - inicio > TimeSpan.FromMinutes(5) ? 1 : fallos + 1;
                            string error = File.Exists(FichaError) ? File.ReadAllText(FichaError) : "";
                            Anotar("el motor se ha parado. " + error);
                            mensaje = "El spotter se ha parado.\n\n" + error;
                            if (fallos >= 3)
                            {
                                mensaje += "\n\nReinicia SimHub. Si sigue igual, haz una captura de esto y envíala.";
                                return;
                            }
                            Thread.Sleep(3000);
                        }
                        if (!File.Exists(Python))
                        {
                            mensaje = "Falta instalar el spotter.\n\nAbre INSTALAR.bat y espera a que termine.";
                            Thread.Sleep(3000);
                            continue;
                        }
                        Arrancar(actualiza);
                        inicio = DateTime.UtcNow;
                    }
                    if (puerto == 0) puerto = LeerPuerto();
                    if (puerto == 0 && File.Exists(FichaMensaje)) mensaje = File.ReadAllText(FichaMensaje) + "\n\nNo cierres SimHub.";
                    if (puerto != 0) datos = Leer(Pedir("/api/simple", null));
                }
                catch (Exception e)
                {
                    Anotar(e.Message);
                    if (puerto == 0) mensaje = "El spotter no arranca.\n\n" + e.Message;
                    Thread.Sleep(3000);
                }
                Thread.Sleep(puerto == 0 ? 300 : Dato("Banco") == "1" ? 80 : 500);   // en la prueba, el dashboard tiene que ir suave
            }
        }

        private static void Arrancar(bool actualiza)
        {
            File.Delete(Ficha);
            File.Delete(FichaError);
            File.Delete(FichaMensaje);
            var info = new ProcessStartInfo(Python, "-W ignore arrancar.py")
            {
                WorkingDirectory = Path.Combine(Raiz, "app"),
                UseShellExecute = false,
                CreateNoWindow = true
            };
            var entorno = info.EnvironmentVariables;
            entorno["SPOTTER_PADRE"] = Process.GetCurrentProcess().Id.ToString();
            entorno["SPOTTER_TOKEN"] = Token;
            entorno["SPOTTER_ACTUALIZAR"] = actualiza ? "1" : "";
            entorno["SPOTTER_DATOS"] = Raiz;
            entorno["UV"] = Path.Combine(Raiz, "uv", "uv.exe");
            entorno["UV_PYTHON_INSTALL_DIR"] = Path.Combine(Raiz, "python");
            entorno["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1";
            entorno["KMP_DUPLICATE_LIB_OK"] = "TRUE";
            entorno["PATH"] = Path.Combine(Raiz, "codex") + Path.PathSeparator + entorno["PATH"];
            mensaje = "Arrancando el spotter...";
            proceso = Process.Start(info);
            Anotar("motor en marcha");
        }

        private static int LeerPuerto()
        {
            if (!File.Exists(Ficha)) return 0;
            string[] partes = File.ReadAllText(Ficha).Split(' ');
            int leido;
            return partes.Length == 2 && partes[1].Trim() == Token && int.TryParse(partes[0], out leido) ? leido : 0;
        }

        private static Dictionary<string, string> Leer(string texto)
        {
            var leidos = new Dictionary<string, string>();
            foreach (string linea in texto.Split('\n'))
            {
                int corte = linea.IndexOf('=');
                if (corte > 0) leidos[linea.Substring(0, corte)] = linea.Substring(corte + 1).Trim();
            }
            return leidos;
        }

        private static string Pedir(string ruta, string cuerpo)
        {
            var peticion = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:" + puerto + ruta);
            peticion.Proxy = null;
            peticion.Timeout = 3000;
            peticion.Headers["X-Token"] = Token;
            if (cuerpo != null)
            {
                byte[] bytes = Encoding.UTF8.GetBytes(cuerpo);
                peticion.Method = "POST";
                peticion.ServicePoint.Expect100Continue = false;
                peticion.ContentLength = bytes.Length;
                using (Stream salida = peticion.GetRequestStream()) salida.Write(bytes, 0, bytes.Length);
            }
            using (WebResponse respuesta = peticion.GetResponse())
            using (var lector = new StreamReader(respuesta.GetResponseStream(), Encoding.UTF8))
                return lector.ReadToEnd();
        }
    }
}
