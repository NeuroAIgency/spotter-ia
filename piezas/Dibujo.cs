using System;
using System.Windows;
using System.Windows.Media;
using ExpressionValue = SimHub.Plugins.OutputPlugins.Dash.GLCDTemplating.ExpressionValue;
using SimHub.Plugins.OutputPlugins.GraphicalDash.Models;

namespace SpotterIA.Piezas
{
    /// <summary>Monta cada pieza con componentes de SimHub.</summary>
    internal static class Dibujo
    {
        private static readonly Color Fondo = Color.FromRgb(20, 25, 32), Suave = Color.FromRgb(154, 166, 180),
            Claro = Color.FromRgb(238, 242, 246), Ambar = Color.FromRgb(255, 176, 0), Carril = Color.FromRgb(40, 49, 60);

        internal static string Dato(string nombre) { return "[SpotterPlugin." + nombre + "]"; }

        /// <summary>El dato, o un guion mientras vale cero.</summary>
        internal static string SiHay(string nombre) { return "if(isnull(" + Dato(nombre) + ",0)>0," + Dato(nombre) + ",'-')"; }

        internal static string Frase(string nombre) { return "isnull(" + Dato(nombre) + ",'')"; }

        internal static Func<DrawableItem> Numero(string titulo, string formula, string ejemplo)
        {
            return () => Grupo(200, 100, Rectangulo(200, 100), Texto(titulo, 12, 8, 176, 24, 16, Suave),
                Atar(Texto(ejemplo, 12, 34, 176, 58, 44, Ambar), "Text", formula));
        }

        internal static Func<DrawableItem> Parrafo(string titulo, string nombre, string ejemplo)
        {
            return () =>
            {
                TextItem frase = Texto(ejemplo, 14, 34, 392, 78, 20, Claro);
                frase.TextWrapping = TextWrapping.Wrap;
                frase.VerticalAlignment = VerticalAlignment.Top;
                return Grupo(420, 120, Rectangulo(420, 120), Texto(titulo, 14, 8, 392, 24, 16, Suave), Atar(frase, "Text", Frase(nombre)));
            };
        }

        internal static Func<DrawableItem> Nota(string titulo, string nombre)
        {
            return () => Grupo(300, 70, Rectangulo(300, 70), Texto(titulo, 12, 8, 200, 28, 18, Suave),
                Alinear(Atar(Texto("75", 218, 6, 70, 32, 26, Ambar), "Text", SiHay(nombre)), HorizontalAlignment.Right),
                Atar(new LinearGaugeItem
                {
                    Name = "Barra", Left = 12, Top = 46, Width = 276, Height = 12, Minimum = 0, Maximum = 100, Value = 75,
                    BackgroundColor = Carril, GaugeColor = Ambar
                }, "Value", "isnull(" + Dato(nombre) + ",0)"));
        }

        internal static Func<DrawableItem> Boton(string titulo, string accion)
        {
            return () =>
            {
                // Sin tecla ni entrada propias: llama directamente a la acción, sin asignar nada en "Controls and events".
                var boton = new ButtonItem
                {
                    Width = 170, Height = 80, SimulateKey = false, TriggerSimHubInputName = "", TriggerAction = "SpotterPlugin." + accion, PressedOpacity = 60
                };
                TextItem letrero = Alinear(Texto(titulo, 6, 6, 158, 68, 20, Ambar), HorizontalAlignment.Center);
                letrero.TextWrapping = TextWrapping.Wrap;
                boton.Childrens.Add(Rectangulo(170, 80));
                boton.Childrens.Add(letrero);
                return boton;
            };
        }

        private static GroupItem Grupo(double ancho, double alto, params DrawableItem[] partes)
        {
            var grupo = new GroupItem { Width = ancho, Height = alto };
            foreach (DrawableItem parte in partes) grupo.Childrens.Add(parte);
            return grupo;
        }

        private static RectangleItem Rectangulo(double ancho, double alto)
        {
            var fondo = new RectangleItem { Name = "Fondo", Left = 0, Top = 0, Width = ancho, Height = alto, BackgroundColor = Fondo };
            fondo.BorderStyle.RadiusTopLeft = fondo.BorderStyle.RadiusTopRight = 10;
            fondo.BorderStyle.RadiusBottomLeft = fondo.BorderStyle.RadiusBottomRight = 10;
            return fondo;
        }

        private static TextItem Texto(string texto, double x, double y, double ancho, double alto, double letra, Color color)
        {
            return new TextItem
            {
                Name = texto.Length > 20 ? "Texto" : texto, Text = texto, Left = x, Top = y, Width = ancho, Height = alto, FontSize = letra, TextColor = color,
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Center
            };
        }

        private static TextItem Alinear(TextItem texto, HorizontalAlignment lado)
        {
            texto.HorizontalAlignment = lado;
            return texto;
        }

        private static T Atar<T>(T parte, string propiedad, string formula) where T : DrawableItem
        {
            if (parte is TextItem) parte.Name = "Dato";
            parte.Bindings[propiedad] = new DashboardBindingData
            {
                TargetPropertyName = propiedad, Mode = BindingMode.Formula, Formula = new ExpressionValue { Expression = formula }
            };
            return parte;
        }
    }
}
