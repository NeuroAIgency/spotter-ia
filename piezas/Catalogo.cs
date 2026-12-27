namespace SpotterIA.Piezas
{
    // SimHub necesita una clase por entrada del menú. Los nombres de los datos y las acciones son los que publica el plugin.
    public class DatoVueltaDeParada : Pieza { public DatoVueltaDeParada() : base("Estrategia", "Vuelta de parada", Dibujo.Numero("Vuelta de parada", Dibujo.SiHay("VueltaDeParada"), "12")) { } }
    public class DatoRepostar : Pieza { public DatoRepostar() : base("Estrategia", "Litros a repostar", Dibujo.Numero("Litros a repostar", Dibujo.SiHay("Repostar"), "32")) { } }
    public class DatoPuestoConGomas : Pieza { public DatoPuestoConGomas() : base("Estrategia", "Puesto con gomas", Dibujo.Numero("Puesto con gomas", Dibujo.SiHay("PuestoConGomas"), "5")) { } }
    public class DatoPuestoSinGomas : Pieza { public DatoPuestoSinGomas() : base("Estrategia", "Puesto sin gomas", Dibujo.Numero("Puesto sin gomas", Dibujo.SiHay("PuestoSinGomas"), "4")) { } }
    public class DatoNota : Pieza { public DatoNota() : base("Piloto", "Nota de piloto", Dibujo.Numero("Nota de piloto", Dibujo.SiHay("Nota"), "75")) { } }
    public class DatoRecord : Pieza { public DatoRecord() : base("Piloto", "Tu récord", Dibujo.Numero("Tu récord", Dibujo.Frase("Record"), "1:46.250")) { } }
    public class DatoEstado : Pieza { public DatoEstado() : base("Radio", "Radio", Dibujo.Numero("Radio", Dibujo.Frase("Estado"), "lista")) { } }
    public class DatoVolumen : Pieza { public DatoVolumen() : base("Radio", "Volumen", Dibujo.Numero("Volumen", Dibujo.Dato("Volumen"), "100")) { } }
    public class TextoPlan : Pieza { public TextoPlan() : base("Estrategia", "Plan del ingeniero", Dibujo.Parrafo("Plan del ingeniero", "Plan", "Para al final de la vuelta 12, echa 32 litros y cambia las cuatro gomas.")) { } }
    public class TextoParadaPuesta : Pieza { public TextoParadaPuesta() : base("Estrategia", "Parada puesta en el juego", Dibujo.Parrafo("Parada puesta en el juego", "ParadaPuesta", "Cuatro gomas y 32 litros")) { } }
    public class TextoCurva : Pieza { public TextoCurva() : base("Conducción", "Entrenador", Dibujo.Parrafo("Entrenador", "Curva", "Curva 5: aceleras 46 metros tarde.")) { } }
    public class TextoDondePierdes : Pieza { public TextoDondePierdes() : base("Conducción", "Donde más pierdes", Dibujo.Parrafo("Donde más pierdes", "DondePierdes", "Curva 5: 0,3 s, frenas 12 metros antes")) { } }
    public class TextoReglajePropuesto : Pieza { public TextoReglajePropuesto() : base("Conducción", "Reglaje propuesto", Dibujo.Parrafo("Reglaje propuesto", "ReglajePropuesto", "Baja un punto la barra delantera.")) { } }
    public class TextoUltimaFrase : Pieza { public TextoUltimaFrase() : base("Radio", "Lo último que ha dicho", Dibujo.Parrafo("Lo último que ha dicho", "UltimaFrase", "Coche detrás a ocho décimas.")) { } }
    public class BarraNotaRitmo : Pieza { public BarraNotaRitmo() : base("Piloto", "Ritmo", Dibujo.Nota("Ritmo", "NotaRitmo")) { } }
    public class BarraNotaConsistencia : Pieza { public BarraNotaConsistencia() : base("Piloto", "Consistencia", Dibujo.Nota("Consistencia", "NotaConsistencia")) { } }
    public class BarraNotaFrenada : Pieza { public BarraNotaFrenada() : base("Piloto", "Frenada", Dibujo.Nota("Frenada", "NotaFrenada")) { } }
    public class BarraNotaNeumaticos : Pieza { public BarraNotaNeumaticos() : base("Piloto", "Neumáticos", Dibujo.Nota("Neumáticos", "NotaNeumaticos")) { } }
    public class BarraNotaDefensa : Pieza { public BarraNotaDefensa() : base("Piloto", "Defensa", Dibujo.Nota("Defensa", "NotaDefensa")) { } }
    public class BarraNotaAdelantamientos : Pieza { public BarraNotaAdelantamientos() : base("Piloto", "Adelantamientos", Dibujo.Nota("Adelantamientos", "NotaAdelantamientos")) { } }
    public class BotonHablarUnToque : Pieza { public BotonHablarUnToque() : base("Botones/Radio", "Hablar", Dibujo.Boton("Hablar", "HablarUnToque")) { } }
    public class BotonCallar : Pieza { public BotonCallar() : base("Botones/Radio", "Callar", Dibujo.Boton("Callar", "Callar")) { } }
    public class BotonRepetir : Pieza { public BotonRepetir() : base("Botones/Radio", "Repetir", Dibujo.Boton("Repetir", "Repetir")) { } }
    public class BotonNoMolestar : Pieza { public BotonNoMolestar() : base("Botones/Radio", "No molestar", Dibujo.Boton("No molestar", "NoMolestar")) { } }
    public class BotonSubirVoz : Pieza { public BotonSubirVoz() : base("Botones/Radio", "Voz +", Dibujo.Boton("Voz +", "SubirVoz")) { } }
    public class BotonBajarVoz : Pieza { public BotonBajarVoz() : base("Botones/Radio", "Voz -", Dibujo.Boton("Voz -", "BajarVoz")) { } }
    public class BotonAvisosSpotter : Pieza { public BotonAvisosSpotter() : base("Botones/Radio", "Avisos del spotter", Dibujo.Boton("Avisos del spotter", "AvisosSpotter")) { } }
    public class BotonGasolina : Pieza { public BotonGasolina() : base("Botones/Preguntas", "Gasolina", Dibujo.Boton("Gasolina", "Gasolina")) { } }
    public class BotonNeumaticos : Pieza { public BotonNeumaticos() : base("Botones/Preguntas", "Neumáticos", Dibujo.Boton("Neumáticos", "Neumaticos")) { } }
    public class BotonRivales : Pieza { public BotonRivales() : base("Botones/Preguntas", "Rivales", Dibujo.Boton("Rivales", "Rivales")) { } }
    public class BotonEstrategia : Pieza { public BotonEstrategia() : base("Botones/Preguntas", "Plan", Dibujo.Boton("Plan", "Estrategia")) { } }
    public class BotonParteDeCarrera : Pieza { public BotonParteDeCarrera() : base("Botones/Preguntas", "Parte de carrera", Dibujo.Boton("Parte de carrera", "ParteDeCarrera")) { } }
    public class BotonEnQuePuestoSalgo : Pieza { public BotonEnQuePuestoSalgo() : base("Botones/Preguntas", "¿En qué puesto salgo?", Dibujo.Boton("¿En qué puesto salgo?", "EnQuePuestoSalgo")) { } }
    public class BotonPonParadaDelPlan : Pieza { public BotonPonParadaDelPlan() : base("Botones/Parada", "Pon la parada del plan", Dibujo.Boton("Pon la parada del plan", "PonParadaDelPlan")) { } }
    public class BotonParadaConGomas : Pieza { public BotonParadaConGomas() : base("Botones/Parada", "Parada con gomas", Dibujo.Boton("Parada con gomas", "ParadaConGomas")) { } }
    public class BotonParadaSinGomas : Pieza { public BotonParadaSinGomas() : base("Botones/Parada", "Parada sin gomas", Dibujo.Boton("Parada sin gomas", "ParadaSinGomas")) { } }
    public class BotonParadaLitroMas : Pieza { public BotonParadaLitroMas() : base("Botones/Parada", "Un litro más", Dibujo.Boton("Un litro más", "ParadaLitroMas")) { } }
    public class BotonParadaLitroMenos : Pieza { public BotonParadaLitroMenos() : base("Botones/Parada", "Un litro menos", Dibujo.Boton("Un litro menos", "ParadaLitroMenos")) { } }
    public class BotonQuienPreparaLaParada : Pieza { public BotonQuienPreparaLaParada() : base("Botones/Parada", "¿Quién prepara la parada?", Dibujo.Boton("¿Quién prepara la parada?", "QuienPreparaLaParada")) { } }
    public class BotonEntrenador : Pieza { public BotonEntrenador() : base("Botones/Coche", "Entrenador", Dibujo.Boton("Entrenador", "Entrenador")) { } }
    public class BotonDondePierdoTiempo : Pieza { public BotonDondePierdoTiempo() : base("Botones/Coche", "¿Dónde pierdo tiempo?", Dibujo.Boton("¿Dónde pierdo tiempo?", "DondePierdoTiempo")) { } }
    public class BotonQueLeToco : Pieza { public BotonQueLeToco() : base("Botones/Coche", "¿Qué le toco?", Dibujo.Boton("¿Qué le toco?", "QueLeToco")) { } }
    public class BotonCrearReglaje : Pieza { public BotonCrearReglaje() : base("Botones/Coche", "Crear reglaje", Dibujo.Boton("Crear reglaje", "CrearReglaje")) { } }
    public class BotonAplicarReglaje : Pieza { public BotonAplicarReglaje() : base("Botones/Coche", "Aplicar reglaje", Dibujo.Boton("Aplicar reglaje", "AplicarReglaje")) { } }
    public class BotonDeshacerReglaje : Pieza { public BotonDeshacerReglaje() : base("Botones/Coche", "Deshacer reglaje", Dibujo.Boton("Deshacer reglaje", "DeshacerReglaje")) { } }
    public class BotonQuienAjusta : Pieza { public BotonQuienAjusta() : base("Botones/Coche", "¿Quién ajusta el coche?", Dibujo.Boton("¿Quién ajusta el coche?", "QuienAjusta")) { } }
}
