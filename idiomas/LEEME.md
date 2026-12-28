# Traducciones

El programa escribe en español. Al decir o enseñar un texto, `prueba/idioma.py` e `idioma.js` lo buscan en `prueba/idiomas.json`. Si falta, sale en español.

- `sueltos.txt`: `español|en|pt|fr|it|de`. **Los textos nuevos van aquí.** Lo que varía se escribe `{0}`, y `{0#}` si solo puede ser un número.
- `t1.txt` y `t2.txt`: la primera tanda. El número es la línea de `textos.txt`.
- `python montar.py` lo junta todo y avisa si a una traducción le falta un hueco.
- `python extraer.py` lista los textos que hay ahora en el programa.
