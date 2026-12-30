-- Puente entre Assetto Corsa y Spotter IA. Se hablan con dos archivos en esta carpeta:
-- estado.json lo escribe esta app; orden.json lo escribe el programa.
local NOMBRE = 'Spotter IA'
local COPIA = 'Spotter IA (copia anterior)'
local RUTA_ESTADO = __dirname .. '/estado.json'
local RUTA_ORDEN = __dirname .. '/orden.json'
local RUTA_PARADA = __dirname .. '/parada.json'
local RUTA_SKIN = __dirname .. '/skin.json'
local RUTA_CHAT = __dirname .. '/chat.json'

local espera = 0
local ultimaOrden = nil
local respuesta = nil
local enCurso = nil
local mensaje = 'Esperando al ingeniero.'
local parada = { ultima = nil, espera = 0, respuesta = nil, pendiente = nil }
local tiempos = nil
local skin = { ultima = nil, espera = 0, respuesta = nil }
local chat = { ultima = nil, espera = 0, enviado = nil, mensajes = {}, n = 0, sesion = tostring(os.time()) }

local function intentar(f, ...)
  local bien, valor = pcall(f, ...)
  if bien then return valor end
  return nil
end

local function editable()
  local sim = intentar(ac.getSim)
  if sim and intentar(function () return sim.fixedSetup end) == true then return false, true end
  return intentar(ac.isSetupAvailableToEdit) == true, false
end

local function ajustes()
  local lista = {}
  for _, s in ipairs(intentar(ac.getSetupSpinners) or {}) do
    if s.name and s.value and s.min and s.max then
      local opciones = nil
      if s.items then
        opciones = {}
        for i = 1, #s.items do opciones[i] = tostring(s.items[i]) end
      end
      lista[#lista + 1] = {
        name = s.name, label = s.label or s.name, value = s.value, min = s.min, max = s.max, step = s.step or 1,
        mult = s.displayMultiplier or 1, units = s.units or '', readOnly = s.readOnly == true, items = opciones
      }
    end
  end
  return lista
end

local function buscar(nombre)
  for _, s in ipairs(intentar(ac.getSetupSpinners) or {}) do
    if s.name == nombre then return s end
  end
  return nil
end

local function guardar(nombre)
  local pista = ac.getTrackID()
  intentar(io.createDir, string.format('%s/%s/%s', ac.getFolder(ac.FolderID.UserSetups), ac.getCarID(0), pista))
  ac.saveCurrentSetup(pista .. '/' .. nombre .. '.ini')
end

local function contestar(id, hechos, fallo)
  respuesta = { id = id, hechos = hechos, error = fallo }
  mensaje = fallo or (enCurso and enCurso.ciego and 'Listo. Sal a pista.') or string.format('Reglaje guardado como "%s".', NOMBRE)
  enCurso = nil
  espera = 0
end

local function empezar(orden)
  if not orden.ciego then guardar(COPIA) end   -- en la prueba a ciegas se cambia varias veces: la copia es la de antes de empezar
  local hechos = {}
  for _, cambio in ipairs(orden.cambios) do
    local s = buscar(cambio.name)
    if s and s.readOnly ~= true then
      local nuevo = math.max(s.min, math.min(s.max, cambio.value))
      hechos[#hechos + 1] = { name = cambio.name, antes = s.value, ahora = nuevo }
      ac.setSetupSpinnerValue(cambio.name, nuevo)
    end
  end
  enCurso = { id = orden.id, hechos = hechos, queda = 0.5, ciego = orden.ciego }
end

local function terminar()
  local buenos = {}
  for _, h in ipairs(enCurso.hechos) do
    local s = buscar(h.name)
    if s then h.ahora = s.value end
    if s and math.abs(h.ahora - h.antes) > 1e-6 then buenos[#buenos + 1] = h end
  end
  -- A ciegas puede tocar el mismo que ya lleva, y no se debe notar.
  if enCurso.ciego then
    guardar(NOMBRE)
    return contestar(enCurso.id, enCurso.hechos, nil)
  end
  if #buenos == 0 then return contestar(enCurso.id, {}, 'El juego no ha aceptado los cambios.') end
  guardar(NOMBRE)
  contestar(enCurso.id, buenos, nil)
end

-- Lo que tarda este coche en boxes, según sus propios datos.
local function tiemposDeBoxes()
  if tiempos == nil then
    tiempos = intentar(function ()
      local ini = ac.INIConfig.carData(0, 'car.ini')
      return { gomas = ini:get('PIT_STOP', 'TYRE_CHANGE_TIME_SEC', 10), litro = ini:get('PIT_STOP', 'FUEL_LITER_TIME_SEC', 0.6) }
    end) or false
  end
  return tiempos or nil
end

local function buscarEnParada(tipo)
  for _, s in ipairs(intentar(ac.getPitstopSpinners) or {}) do
    if s.type == tipo or (tipo == 'repair' and string.find(string.upper(tostring(s.name)), 'REPAIR', 1, true)) then return s end
  end
  return nil
end

local function ponerParada(orden)
  if not ac.getPitstopSpinners or not ac.setPitstopSpinnerValue then
    return nil, 'Hace falta una versión más nueva de Custom Shaders Patch para tocar la parada.'
  end
  local puestos = {}
  local function poner(tipo, valor)
    local s = buscarEnParada(tipo)
    if not s or s.readOnly == true then return false end
    local final = math.max(s.min, math.min(s.max, math.floor(valor + 0.5)))
    ac.setPitstopSpinnerValue(s.name, final)
    puestos[#puestos + 1] = { tipo = tipo, valor = final }
    return true
  end
  if orden.litros and not poner('fuel', math.ceil(orden.litros)) then return nil, 'Este coche no deja elegir la gasolina de la parada.' end
  if orden.gomas == 'ninguna' then
    local s = buscarEnParada('compound')
    if s then poner('compound', s.min) end
  elseif orden.gomas then
    local coche = ac.getCar(0)
    if not poner('compound', coche and coche.compoundIndex or 0) then return nil, 'Este coche no deja elegir las gomas de la parada.' end
  end
  if orden.reparar ~= nil then
    local s = buscarEnParada('repair')
    if s then poner('repair', orden.reparar and s.max or s.min) end
  end
  return puestos, nil
end

local function pasoParada(dt)
  if parada.pendiente then
    parada.pendiente.queda = parada.pendiente.queda - dt
    if parada.pendiente.queda > 0 then return end
    local fallo = nil
    for _, p in ipairs(parada.pendiente.puestos) do
      local s = buscarEnParada(p.tipo)
      if not s or math.abs(s.value - p.valor) > 0.5 then fallo = 'Assetto Corsa no ha aceptado la parada. Míralo en su menú de boxes.' end
    end
    parada.respuesta = { id = parada.pendiente.id, error = fallo }
    parada.pendiente = nil
    espera = 0
    return
  end
  parada.espera = parada.espera - dt
  if parada.espera > 0 then return end
  parada.espera = 0.5
  if not io.fileExists(RUTA_PARADA) then return end
  local texto = io.load(RUTA_PARADA)
  local orden = texto and #texto > 0 and intentar(JSON.parse, texto)
  if type(orden) ~= 'table' or not orden.id or orden.id == parada.ultima then return end
  parada.ultima = orden.id
  local puestos, fallo = ponerParada(orden)
  if fallo then
    parada.respuesta = { id = orden.id, error = fallo }
    espera = 0
  else
    parada.pendiente = { id = orden.id, puestos = puestos, queda = 0.3 }
  end
end

-- La skin del equipo, puesta en el coche sin salir de la sesión. Solo se ve en este PC.
local function pasoSkin(dt)
  skin.espera = skin.espera - dt
  if skin.espera > 0 then return end
  skin.espera = 1
  if not io.fileExists(RUTA_SKIN) then return end
  local texto = io.load(RUTA_SKIN)
  local orden = texto and #texto > 0 and intentar(JSON.parse, texto)
  if type(orden) ~= 'table' or not orden.id or orden.id == skin.ultima then return end
  local primera = skin.ultima == nil and skin.respuesta == nil
  skin.ultima = orden.id
  -- Al entrar en una sesión nueva manda la skin que haya elegido el piloto, no la última que se probó.
  if primera and os.time() - (tonumber(orden.id) or 0) > 30 then return end
  if orden.coche ~= ac.getCarID(0) then return end
  local coche = ac.findNodes('carRoot:0')
  if coche:empty() or not coche.applySkin then
    skin.respuesta = { id = orden.id, error = 'hace falta una versión más nueva de Custom Shaders Patch' }
  else
    coche:applySkin(orden.texturas)
    skin.respuesta = { id = orden.id }
  end
  espera = 0
end

-- El chat: lo que escriben los demás se guarda para contárselo al piloto, y lo que manda él sale por aquí.
local function enLinea()
  local sim = intentar(ac.getSim)
  return sim ~= nil and intentar(function () return sim.isOnlineRace end) == true
end

if ac.onChatMessage then
  intentar(ac.onChatMessage, function (texto, coche)
    -- -1 es el servidor y 0 es él mismo. Lo que empieza por $ son datos de otras apps.
    if type(texto) ~= 'string' or not coche or coche <= 0 or #texto > 256 or string.sub(texto, 1, 1) == '$' then return end
    chat.n = chat.n + 1
    chat.mensajes[#chat.mensajes + 1] = { n = chat.n, quien = tostring(intentar(ac.getDriverName, coche) or ''), texto = texto }
    if #chat.mensajes > 12 then table.remove(chat.mensajes, 1) end
    espera = 0
  end)
end

local function pasoChat(dt)
  chat.espera = chat.espera - dt
  if chat.espera > 0 then return end
  chat.espera = 0.3
  if not io.fileExists(RUTA_CHAT) then return end
  local texto = io.load(RUTA_CHAT)
  local orden = texto and #texto > 0 and intentar(JSON.parse, texto)
  if type(orden) ~= 'table' or not orden.id or orden.id == chat.ultima then return end
  chat.ultima = orden.id
  -- Un mensaje de hace rato, de antes de entrar en la sesión, ya no viene a cuento.
  if os.time() - (tonumber(orden.id) or 0) > 15 then return end
  if type(orden.texto) ~= 'string' or #orden.texto == 0 or #orden.texto > 300 then return end
  if not enLinea() or not ac.sendChatMessage then
    chat.enviado = { id = orden.id, error = 'Aquí no hay a quién escribir: no estás en línea.' }
  else
    ac.sendChatMessage(orden.texto)
    chat.enviado = { id = orden.id }
  end
  espera = 0
end

-- La lluvia la pone Custom Shaders Patch. Sin él, o con el tiempo seco, estos datos no están.
local function tiempoQueHace()
  local sim = intentar(ac.getSim)
  if not sim then return nil end
  local lluvia = intentar(function () return sim.rainIntensity end)
  local moja = intentar(function () return sim.rainWetness end)
  local agua = intentar(function () return sim.rainWater end)
  if type(lluvia) ~= 'number' then return nil end
  return { lluvia = lluvia, mojado = math.max(tonumber(moja) or 0, tonumber(agua) or 0) }
end

local function leerOrden()
  if not io.fileExists(RUTA_ORDEN) then return nil end
  local texto = io.load(RUTA_ORDEN)
  local orden = texto and #texto > 0 and intentar(JSON.parse, texto)
  if type(orden) ~= 'table' or not orden.id or orden.id == ultimaOrden then return nil end
  return orden
end

local function paso(dt)
  if enCurso then
    enCurso.queda = enCurso.queda - dt
    if enCurso.queda <= 0 then terminar() end
    return
  end
  espera = espera - dt
  if espera > 0 then return end

  local puede, impuesto = editable()
  espera = puede and 0.5 or 3
  local orden = leerOrden()
  if orden then
    if orden.cancelada or orden.coche ~= ac.getCarID(0) or orden.pista ~= ac.getTrackID() then
      ultimaOrden = orden.id
    elseif impuesto then
      ultimaOrden = orden.id
      contestar(orden.id, {}, 'Esta sesión no deja cambiar el reglaje.')
    elseif puede then
      ultimaOrden = orden.id
      empezar(orden)
      return
    else
      mensaje = 'Cambios preparados: abre el menú de reglajes en boxes.'
    end
  end
  io.save(RUTA_ESTADO, JSON.stringify({
    coche = ac.getCarID(0), nombre = ac.getCarName(0), pista = ac.getTrackID(),
    editable = puede, impuesto = impuesto, ajustes = ajustes(), respuesta = respuesta,
    parada = parada.respuesta, skin = skin.respuesta, boxes = tiemposDeBoxes(), tiempo = tiempoQueHace(),
    chat = { sesion = chat.sesion, en_linea = enLinea(), yo = tostring(intentar(ac.getDriverName, 0) or ''), enviado = chat.enviado, mensajes = chat.mensajes }
  }), true)
end

function script.update(dt)
  local bienParada, falloParada = pcall(pasoParada, dt)
  if not bienParada then
    ac.log('Spotter IA, parada: ' .. tostring(falloParada))
    if parada.ultima then parada.respuesta = { id = parada.ultima, error = 'Ha fallado al cambiar la parada.' } end
    parada.pendiente = nil
    parada.espera = 5
    espera = 0
  end
  local bienSkin, falloSkin = pcall(pasoSkin, dt)
  if not bienSkin then
    ac.log('Spotter IA, skin: ' .. tostring(falloSkin))
    if skin.ultima then skin.respuesta = { id = skin.ultima, error = 'ha fallado al cambiar las texturas' } end
    skin.espera = 5
    espera = 0
  end
  local bienChat, falloChat = pcall(pasoChat, dt)
  if not bienChat then
    ac.log('Spotter IA, chat: ' .. tostring(falloChat))
    if chat.ultima then chat.enviado = { id = chat.ultima, error = 'Ha fallado al escribir en el chat.' } end
    chat.espera = 5
    espera = 0
  end
  local bien, fallo = pcall(paso, dt)
  if not bien then
    ac.log('Spotter IA: ' .. tostring(fallo))
    if enCurso then
      contestar(enCurso.id, {}, 'Ha fallado al aplicar el reglaje.')
    end
    espera = 5
  end
end

function script.windowMain()
  ui.textWrapped(mensaje)
end
