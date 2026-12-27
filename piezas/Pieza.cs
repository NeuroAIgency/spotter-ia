using System;
using System.Collections.ObjectModel;
using System.ComponentModel;
using System.Linq;
using System.Windows.Threading;
using Newtonsoft.Json;
using SimHub.Plugins.OutputPlugins.GraphicalDash;
using SimHub.Plugins.OutputPlugins.GraphicalDash.Models;

namespace SpotterIA.Piezas
{
    /// <summary>
    /// Una entrada del menú "Quick components" de Dash Studio. Al añadirla se cambia por componentes normales de SimHub:
    /// así se editan como cualquier otro, se ven en el móvil y en la pantalla del volante (que no conocen tipos ajenos)
    /// y el dashboard sigue abriéndose en un SimHub sin este plugin.
    /// </summary>
    public abstract class Pieza : TextItem, IBuiltIn
    {
        private readonly string categoria, nombre;
        private readonly Func<DrawableItem> crear;

        protected Pieza(string categoria, string nombre, Func<DrawableItem> crear)
        {
            this.categoria = "Spotter IA/" + categoria;
            this.nombre = nombre;
            this.crear = crear;
        }

        [Browsable(false)]
        [JsonIgnore]
        public string Category { get { return categoria; } }

        [Browsable(false)]
        public override string ComponentTypeName { get { return nombre; } }

        public override void SetDesignerDefaults()
        {
            Text = nombre;
            FontSize = 20;
            Width = 300;
            // SimHub todavía tiene que terminar de añadirla: el cambio se hace justo después.
            Dispatcher.CurrentDispatcher.BeginInvoke(DispatcherPriority.Background, new Action(Cambiar));
        }

        /// <summary>Se quita a sí misma y deja en su sitio los componentes de SimHub.</summary>
        public void Cambiar()
        {
            try
            {
                Dashboard panel = Owner;
                Screen pantalla = Screen;
                ObservableCollection<IGDashItem> lista = panel.GetParentCollection(this) ?? pantalla.Items;
                if (!lista.Contains(this)) return;
                DrawableItem pieza = Copiar(crear());
                pieza.Left = Left;
                pieza.Top = Top;
                pieza.Name = Libre(lista, "Spotter " + nombre);
                pieza.Init(panel.Editor, panel, pantalla, true);
                lista.Remove(this);
                using (panel.Editor.Commands.UndoGroup()) panel.Editor.Commands.AddItem(lista, pieza);
                pantalla.SetSelectedItem(pieza);
            }
            catch (Exception e)
            {
                SimHub.Logging.Current.Error("Spotter IA: no he podido crear la pieza " + nombre + ". " + e);
            }
        }

        private static string Libre(ObservableCollection<IGDashItem> lista, string nombre)
        {
            string libre = nombre;
            for (int i = 2; lista.Any(x => x.Name == libre); i++) libre = nombre + " " + i;
            return libre;
        }

        // La misma ida y vuelta que hace SimHub al copiar y pegar.
        private static DrawableItem Copiar(DrawableItem original)
        {
            var ajustes = new JsonSerializerSettings { TypeNameHandling = TypeNameHandling.Auto, NullValueHandling = NullValueHandling.Ignore };
            return (DrawableItem)JsonConvert.DeserializeObject<IGDashItem>(JsonConvert.SerializeObject(original, typeof(IGDashItem), ajustes), ajustes);
        }
    }
}
