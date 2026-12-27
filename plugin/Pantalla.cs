using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Threading;

namespace SpotterIA
{
    /// <summary>
    /// Enseña la pantalla del spotter dentro de SimHub. WebView2 se usa por reflexión
    /// para valer con la versión que traiga cada SimHub.
    /// </summary>
    internal class Pantalla : UserControl
    {
        private readonly Grid rejilla = new Grid();
        private readonly TextBlock texto = new TextBlock
        {
            FontSize = 16, TextWrapping = TextWrapping.Wrap, Foreground = Brushes.White, Margin = new Thickness(0, 0, 0, 16)
        };
        private readonly Button abrir = new Button
        {
            Content = "Abrir en el navegador", Padding = new Thickness(14, 8, 14, 8),
            HorizontalAlignment = HorizontalAlignment.Left, Visibility = Visibility.Collapsed
        };
        private readonly DispatcherTimer reloj = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(400) };
        private FrameworkElement hueco;
        private FrameworkElement web;
        private string cargada;
        private string fallo;

        internal Pantalla()
        {
            var aviso = new StackPanel { Margin = new Thickness(24), MaxWidth = 760, HorizontalAlignment = HorizontalAlignment.Left };
            aviso.Children.Add(texto);
            aviso.Children.Add(abrir);
            rejilla.Background = new SolidColorBrush(Color.FromRgb(11, 14, 18));
            rejilla.Children.Add(aviso);
            Content = rejilla;
            MinHeight = 500;
            HorizontalAlignment = HorizontalAlignment.Stretch;
            VerticalAlignment = VerticalAlignment.Stretch;
            abrir.Click += delegate { if (Motor.Url != null) Process.Start(Motor.Url); };
            reloj.Tick += delegate { Actualizar(); };
            Loaded += AlMostrar;
            Unloaded += AlOcultar;
        }

        private void AlMostrar(object origen, RoutedEventArgs e)
        {
            OcuparTodo();
            Actualizar();
            reloj.Start();
        }

        private void AlOcultar(object origen, RoutedEventArgs e)
        {
            reloj.Stop();
            if (hueco != null) hueco.SizeChanged -= AlCambiarHueco;
            hueco = null;
            Quitar();
            cargada = null;
        }

        private void Actualizar()
        {
            string url = Motor.Url;
            if (url != cargada)
            {
                Quitar();
                fallo = null;
                if (url != null) Cargar(url);
                cargada = url;
            }
            texto.Text = fallo ?? Motor.Mensaje;
            abrir.Visibility = fallo != null && url != null ? Visibility.Visible : Visibility.Collapsed;
        }

        private void Cargar(string url)
        {
            try
            {
                string carpeta = Path.GetDirectoryName(typeof(SimHub.Plugins.IPlugin).Assembly.Location);
                Assembly libreria = Assembly.LoadFrom(Path.Combine(carpeta, "Microsoft.Web.WebView2.Wpf.dll"));
                Type tipo = libreria.GetType("Microsoft.Web.WebView2.Wpf.WebView2", true);
                web = (FrameworkElement)Activator.CreateInstance(tipo);

                // Por defecto guardaría sus datos junto a SimHub, donde no se puede escribir.
                PropertyInfo ajustes = tipo.GetProperty("CreationProperties");
                object valores = Activator.CreateInstance(ajustes.PropertyType);
                ajustes.PropertyType.GetProperty("UserDataFolder").SetValue(valores, Path.Combine(Motor.Raiz, "webview"), null);
                ajustes.SetValue(web, valores, null);

                EventInfo listo = tipo.GetEvent("CoreWebView2InitializationCompleted");
                MethodInfo metodo = GetType().GetMethod("AlIniciarWeb", BindingFlags.Instance | BindingFlags.NonPublic);
                listo.AddEventHandler(web, Delegate.CreateDelegate(listo.EventHandlerType, this, metodo));

                rejilla.Children.Add(web);
                tipo.GetProperty("Source").SetValue(web, new Uri(url), null);
            }
            catch (Exception e)
            {
                Fallar(e);
            }
        }

        private void AlIniciarWeb(object origen, EventArgs e)
        {
            if (!ReferenceEquals(origen, web)) return;
            if ((bool)e.GetType().GetProperty("IsSuccess").GetValue(e, null)) return;
            var causa = (Exception)e.GetType().GetProperty("InitializationException").GetValue(e, null);
            Dispatcher.BeginInvoke(new Action(() => Fallar(causa)));
        }

        private void Fallar(Exception e)
        {
            Quitar();
            Exception causa = e is TargetInvocationException && e.InnerException != null ? e.InnerException : e;
            fallo = "El spotter está funcionando, pero no se puede enseñar aquí dentro.\n\n" + (causa == null ? "" : causa.Message);
            Motor.Anotar("pantalla: " + causa);
        }

        private void Quitar()
        {
            if (web == null) return;
            FrameworkElement vieja = web;
            web = null;
            rejilla.Children.Remove(vieja);
            var desechable = vieja as IDisposable;
            if (desechable != null) desechable.Dispose();
        }

        /// <summary>SimHub estrecha las pantallas de los plugins; esta aprovecha todo el espacio.</summary>
        private void OcuparTodo()
        {
            for (DependencyObject d = VisualTreeHelper.GetParent(this); d != null; d = VisualTreeHelper.GetParent(d))
            {
                PropertyInfo limite = d.GetType().Name == "SHLimitedWidthSection" ? d.GetType().GetProperty("IsRestrictionEnabled") : null;
                if (limite != null && limite.CanWrite) limite.SetValue(d, false, null);
                var elemento = d as FrameworkElement;
                if (elemento == null || elemento.Name != "TheContent") continue;
                hueco = elemento;
                hueco.SizeChanged += AlCambiarHueco;
                AjustarAlto();
                break;
            }
        }

        private void AlCambiarHueco(object origen, SizeChangedEventArgs e)
        {
            AjustarAlto();
        }

        private void AjustarAlto()
        {
            if (hueco != null && hueco.ActualHeight > 100) Height = hueco.ActualHeight;
        }
    }
}
