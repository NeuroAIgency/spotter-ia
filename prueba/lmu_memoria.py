"""La memoria que publica Le Mans Ultimate, leída directamente: llega todo a la vez, veinte veces por segundo, sin cargar a SimHub.

SimHub pasa lo común a todos los juegos. De aquí sale lo demás: los ajustes del volante, el híbrido, los límites de pista, la goma por dentro y su temperatura ideal.
Si el juego cambia su memoria en una actualización, lo leído no cuadra, se descarta y se sigue con lo que dé SimHub."""
import ctypes
import math
import sys
from ctypes import *  # noqa: F403 - los tipos de abajo son todos suyos

RUEDAS = ("FL", "FR", "RL", "RR")


# --- cómo está puesta la memoria ---------------------------------------------------------------------------
class TelemVect3(Structure):
    _pack_ = 4
    _fields_ = [("x", c_double), ("y", c_double), ("z", c_double)]
class TelemWheelV01(Structure):
    _pack_ = 4
    _fields_ = [("mSuspensionDeflection", c_double), ("mRideHeight", c_double), ("mSuspForce", c_double), ("mBrakeTemp", c_double), ("mBrakePressure", c_double), ("mRotation", c_double), ("mLateralPatchVel", c_double), ("mLongitudinalPatchVel", c_double), ("mLateralGroundVel", c_double), ("mLongitudinalGroundVel", c_double), ("mCamber", c_double), ("mLateralForce", c_double), ("mLongitudinalForce", c_double), ("mTireLoad", c_double), ("mGripFract", c_double), ("mPressure", c_double), ("mTemperature", c_double * 3), ("mWear", c_double), ("mTerrainName", c_uint8 * 16), ("mSurfaceType", c_uint8), ("mFlat", c_uint8), ("mDetached", c_uint8), ("mStaticUndeflectedRadius", c_uint8), ("mVerticalTireDeflection", c_double), ("mWheelYLocation", c_double), ("mToe", c_double), ("mTireCarcassTemperature", c_double), ("mTireInnerLayerTemperature", c_double * 3), ("mOptimalTemp", c_float), ("mCompoundIndex", c_uint8), ("mCompoundType", c_uint8), ("mExpansion", c_uint8 * 18)]
class TelemInfoV01(Structure):
    _pack_ = 4
    _fields_ = [("mID", c_int32), ("mDeltaTime", c_double), ("mElapsedTime", c_double), ("mLapNumber", c_int32), ("mLapStartET", c_double), ("mVehicleName", c_uint8 * 64), ("mTrackName", c_uint8 * 64), ("mPos", TelemVect3), ("mLocalVel", TelemVect3), ("mLocalAccel", TelemVect3), ("mOri", TelemVect3 * 3), ("mLocalRot", TelemVect3), ("mLocalRotAccel", TelemVect3), ("mGear", c_int32), ("mEngineRPM", c_double), ("mEngineWaterTemp", c_double), ("mEngineOilTemp", c_double), ("mClutchRPM", c_double), ("mUnfilteredThrottle", c_double), ("mUnfilteredBrake", c_double), ("mUnfilteredSteering", c_double), ("mUnfilteredClutch", c_double), ("mFilteredThrottle", c_double), ("mFilteredBrake", c_double), ("mFilteredSteering", c_double), ("mFilteredClutch", c_double), ("mSteeringShaftTorque", c_double), ("mFront3rdDeflection", c_double), ("mRear3rdDeflection", c_double), ("mFrontWingHeight", c_double), ("mFrontRideHeight", c_double), ("mRearRideHeight", c_double), ("mDrag", c_double), ("mFrontDownforce", c_double), ("mRearDownforce", c_double), ("mFuel", c_double), ("mEngineMaxRPM", c_double), ("mScheduledStops", c_uint8), ("mOverheating", c_uint8), ("mDetached", c_uint8), ("mHeadlights", c_uint8), ("mDentSeverity", c_uint8 * 8), ("mLastImpactET", c_double), ("mLastImpactMagnitude", c_double), ("mLastImpactPos", TelemVect3), ("mEngineTorque", c_double), ("mCurrentSector", c_int32), ("mSpeedLimiter", c_uint8), ("mMaxGears", c_uint8), ("mFrontTireCompoundIndex", c_uint8), ("mRearTireCompoundIndex", c_uint8), ("mFuelCapacity", c_double), ("mFrontFlapActivated", c_uint8), ("mRearFlapActivated", c_uint8), ("mRearFlapLegalStatus", c_uint8), ("mIgnitionStarter", c_uint8), ("mFrontTireCompoundName", c_uint8 * 18), ("mRearTireCompoundName", c_uint8 * 18), ("mSpeedLimiterAvailable", c_uint8), ("mAntiStallActivated", c_uint8), ("mUnused", c_uint8 * 2), ("mVisualSteeringWheelRange", c_float), ("mRearBrakeBias", c_double), ("mTurboBoostPressure", c_double), ("mPhysicsToGraphicsOffset", c_float * 3), ("mPhysicalSteeringWheelRange", c_float), ("mDeltaBest", c_double), ("mBatteryChargeFraction", c_double), ("mElectricBoostMotorTorque", c_double), ("mElectricBoostMotorRPM", c_double), ("mElectricBoostMotorTemperature", c_double), ("mElectricBoostWaterTemperature", c_double), ("mElectricBoostMotorState", c_uint8), ("mLapInvalidated", c_uint8), ("mABSActive", c_uint8), ("mTCActive", c_uint8), ("mSpeedLimiterActive", c_uint8), ("mWiperState", c_uint8), ("mTC", c_uint8), ("mTCMax", c_uint8), ("mTCSlip", c_uint8), ("mTCSlipMax", c_uint8), ("mTCCut", c_uint8), ("mTCCutMax", c_uint8), ("mABS", c_uint8), ("mABSMax", c_uint8), ("mMotorMap", c_uint8), ("mMotorMapMax", c_uint8), ("mMigration", c_uint8), ("mMigrationMax", c_uint8), ("mFrontAntiSway", c_uint8), ("mFrontAntiSwayMax", c_uint8), ("mRearAntiSway", c_uint8), ("mRearAntiSwayMax", c_uint8), ("mLiftAndCoastProgress", c_uint8), ("mTrackLimitsSteps", c_uint8), ("mRegen", c_float), ("mSoC", c_float), ("mVirtualEnergy", c_float), ("mTimeGapCarAhead", c_float), ("mTimeGapCarBehind", c_float), ("mTimeGapPlaceAhead", c_float), ("mTimeGapPlaceBehind", c_float), ("mVehicleModel", c_uint8 * 30), ("mVehicleClass", c_uint8), ("mVehicleChampionship", c_uint8), ("mExpansion", c_uint8 * 20), ("mWheel", TelemWheelV01 * 4)]
class VehicleScoringInfoV01(Structure):
    _pack_ = 4
    _fields_ = [("mID", c_int32), ("mDriverName", c_uint8 * 32), ("mVehicleName", c_uint8 * 64), ("mTotalLaps", c_int16), ("mSector", c_int8), ("mFinishStatus", c_int8), ("mLapDist", c_double), ("mPathLateral", c_double), ("mTrackEdge", c_double), ("mBestSector1", c_double), ("mBestSector2", c_double), ("mBestLapTime", c_double), ("mLastSector1", c_double), ("mLastSector2", c_double), ("mLastLapTime", c_double), ("mCurSector1", c_double), ("mCurSector2", c_double), ("mNumPitstops", c_int16), ("mNumPenalties", c_int16), ("mIsPlayer", c_uint8), ("mControl", c_int8), ("mInPits", c_uint8), ("mPlace", c_uint8), ("mVehicleClass", c_uint8 * 32), ("mTimeBehindNext", c_double), ("mLapsBehindNext", c_int32), ("mTimeBehindLeader", c_double), ("mLapsBehindLeader", c_int32), ("mLapStartET", c_double), ("mPos", TelemVect3), ("mLocalVel", TelemVect3), ("mLocalAccel", TelemVect3), ("mOri", TelemVect3 * 3), ("mLocalRot", TelemVect3), ("mLocalRotAccel", TelemVect3), ("mHeadlights", c_uint8), ("mPitState", c_uint8), ("mServerScored", c_uint8), ("mIndividualPhase", c_uint8), ("mQualification", c_int32), ("mTimeIntoLap", c_double), ("mEstimatedLapTime", c_double), ("mPitGroup", c_uint8 * 24), ("mFlag", c_uint8), ("mUnderYellow", c_uint8), ("mCountLapFlag", c_uint8), ("mInGarageStall", c_uint8), ("mUpgradePack", c_uint8 * 16), ("mPitLapDist", c_float), ("mBestLapSector1", c_float), ("mBestLapSector2", c_float), ("mSteamID", c_uint64), ("mVehFilename", c_uint8 * 32), ("mAttackMode", c_int16), ("mFuelFraction", c_uint8), ("mDRSState", c_uint8), ("mExpansion", c_uint8 * 4)]
class ScoringInfoV01(Structure):
    _pack_ = 4
    _fields_ = [("mTrackName", c_uint8 * 64), ("mSession", c_int32), ("mCurrentET", c_double), ("mEndET", c_double), ("mMaxLaps", c_int32), ("mLapDist", c_double), ("mResultsStream", c_uint64), ("mNumVehicles", c_int32), ("mGamePhase", c_uint8), ("mYellowFlagState", c_int8), ("mSectorFlag", c_int8 * 3), ("mStartLight", c_uint8), ("mNumRedLights", c_uint8), ("mInRealtime", c_uint8), ("mPlayerName", c_uint8 * 32), ("mPlrFileName", c_uint8 * 64), ("mDarkCloud", c_double), ("mRaining", c_double), ("mAmbientTemp", c_double), ("mTrackTemp", c_double), ("mWind", TelemVect3), ("mMinPathWetness", c_double), ("mMaxPathWetness", c_double), ("mGameMode", c_uint8), ("mIsPasswordProtected", c_uint8), ("mServerPort", c_uint16), ("mServerPublicIP", c_uint32), ("mMaxPlayers", c_int32), ("mServerName", c_uint8 * 32), ("mStartET", c_float), ("mAvgPathWetness", c_double), ("mSessionTimeRemaining", c_float), ("mTimeOfDay", c_float), ("mIsFixedSetup", c_uint8), ("mTrackGripLevel", c_uint8), ("mCloudCoverage", c_uint8), ("mTrackLimitsStepsPerPenalty", c_uint8), ("mTrackLimitsStepsPerPoint", c_uint8), ("mExpansion", c_uint8 * 187), ("mVehicle", c_uint64)]
class ApplicationStateV01(Structure):
    _pack_ = 4
    _fields_ = [("mAppWindow", c_uint64), ("mWidth", c_uint32), ("mHeight", c_uint32), ("mRefreshRate", c_uint32), ("mWindowed", c_uint32), ("mOptionsLocation", c_uint8), ("mOptionsPage", c_uint8 * 31), ("mExpansion", c_uint8 * 204)]
class SharedMemoryPathData(Structure):
    _pack_ = 4
    _fields_ = [("userData", c_uint8 * 260), ("customVariables", c_uint8 * 260), ("stewardResults", c_uint8 * 260), ("playerProfile", c_uint8 * 260), ("pluginsFolder", c_uint8 * 260)]
class SharedMemoryScoringData(Structure):
    _pack_ = 4
    _fields_ = [("scoringInfo", ScoringInfoV01), ("scoringStreamSize", c_uint8 * 12), ("vehScoringInfo", VehicleScoringInfoV01 * 104), ("scoringStream", c_uint8 * 65536)]
class SharedMemoryTelemetryData(Structure):
    _pack_ = 4
    _fields_ = [("activeVehicles", c_uint8), ("playerVehicleIdx", c_uint8), ("playerHasVehicle", c_uint8), ("telemInfo", TelemInfoV01 * 104)]
class SharedMemoryGeneric(Structure):
    _pack_ = 4
    _fields_ = [("events", c_uint32 * 16), ("gameVersion", c_int32), ("FFBTorque", c_float), ("appInfo", ApplicationStateV01)]
class SharedMemoryObjectOut(Structure):
    _pack_ = 4
    _fields_ = [("generic", SharedMemoryGeneric), ("paths", SharedMemoryPathData), ("scoring", SharedMemoryScoringData), ("telemetry", SharedMemoryTelemetryData)]


# --- leerla ------------------------------------------------------------------------------------------------
NOMBRE, TODO = "LMU_Data", sizeof(SharedMemoryObjectOut)
_SCORING, _TELEMETRIA = SharedMemoryObjectOut.scoring.offset, SharedMemoryObjectOut.telemetry.offset
_COCHES = _SCORING + SharedMemoryScoringData.vehScoringInfo.offset
_FICHAS = _TELEMETRIA + SharedMemoryTelemetryData.telemInfo.offset
MAXIMO = 104


def texto(b):
    return bytes(b).split(b"\0")[0].decode("utf-8", "replace").strip()


def descifrar(trozo):
    """(sesión, clasificación del piloto, telemetría del piloto) o None. trozo(desde, cuánto) -> los octetos de esa parte."""
    info = ScoringInfoV01.from_buffer_copy(trozo(_SCORING, sizeof(ScoringInfoV01)))
    activos, _, tiene = trozo(_TELEMETRIA, 3)
    if not 0 < info.mNumVehicles <= MAXIMO or not 0 < activos <= MAXIMO or not tiene:
        return None
    coches = (VehicleScoringInfoV01 * info.mNumVehicles).from_buffer_copy(trozo(_COCHES, info.mNumVehicles * sizeof(VehicleScoringInfoV01)))
    yo = next((c for c in coches if c.mIsPlayer == 1), None)
    if yo is None:
        return None
    # Los dos listados no van en el mismo orden: se busca por el número de coche.
    paso = sizeof(TelemInfoV01)
    for i in range(activos):
        if int.from_bytes(trozo(_FICHAS + i * paso, 4), "little", signed=True) != yo.mID:
            continue
        for _ in range(3):   # el juego escribe mientras se lee: si ha cambiado a mitad, otra vez
            t = TelemInfoV01.from_buffer_copy(trozo(_FICHAS + i * paso, paso))
            if TelemInfoV01.from_buffer_copy(trozo(_FICHAS + i * paso, paso)).mElapsedTime == t.mElapsedTime:
                break
        return (info, yo, t) if cuadra(info, t) else None
    return None


def cuadra(info, t):
    """Si el juego ha movido algo de sitio, aquí salen disparates."""
    bien = lambda x, a, b: math.isfinite(x) and a <= x <= b
    return (bien(info.mLapDist, 100, 60000) and bien(info.mRaining, 0, 1.01) and bien(t.mFuel, -0.1, 400) and bien(t.mFuelCapacity, 0, 400) and bien(t.mEngineMaxRPM, 0, 30000) and bien(t.mRearBrakeBias, 0, 1)
            and bien(t.mVirtualEnergy, -0.01, 101) and all(bien(r.mPressure, 0, 700) and bien(r.mWear, -0.01, 1.01) and bien(r.mTireCarcassTemperature, 0, 900) for r in t.mWheel))


class Memoria:
    """Se abre solo para leer: crearla nosotros antes que el juego podría estorbarle."""

    def __init__(self):
        self.vista, self.k = None, None
        if sys.platform == "win32":
            self.k = ctypes.WinDLL("kernel32", use_last_error=True)
            self.k.OpenFileMappingW.restype = self.k.MapViewOfFile.restype = ctypes.c_void_p
            self.k.OpenFileMappingW.argtypes = (ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p)
            self.k.MapViewOfFile.argtypes = (ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_size_t)
            self.k.UnmapViewOfFile.argtypes = self.k.CloseHandle.argtypes = (ctypes.c_void_p,)

    def leer(self):
        if not self.k:
            return None
        if not self.vista:
            asa = self.k.OpenFileMappingW(4, 0, NOMBRE)   # 4: solo leer
            if not asa:
                return None
            self.vista = self.k.MapViewOfFile(asa, 4, 0, 0, TODO)
            self.k.CloseHandle(asa)
            if not self.vista:
                return None   # es más pequeña de lo que toca: otra versión del juego
        return descifrar(lambda desde, cuanto: ctypes.string_at(self.vista + desde, cuanto))

    def soltar(self):
        if self.vista:
            self.k.UnmapViewOfFile(self.vista)
            self.vista = None


# --- todo, para quien quiera verlo ----------------------------------------------------------------------------
_KELVIN = ("mTemperature", "mTireCarcassTemperature", "mTireInnerLayerTemperature")
_FUERA = {"mExpansion", "mUnused", "mVehicle", "mResultsStream", "mServerPublicIP", "mServerPort", "mSteamID", "mPhysicsToGraphicsOffset"}


def _suelto(valor, nombre):
    if isinstance(valor, float):
        return round(valor - 273.15 if nombre in _KELVIN and valor > 100 else valor, 4) if math.isfinite(valor) else None
    return valor


def aplanar(cosa, delante=""):
    """{nombre del juego: valor} de una de sus fichas, con las temperaturas de las gomas en grados."""
    r = {}
    for nombre, *_ in cosa._fields_:
        if nombre in _FUERA:
            continue
        v, clave = getattr(cosa, nombre), delante + nombre
        if isinstance(v, Structure):
            r.update(aplanar(v, clave + "."))
        elif isinstance(v, Array):
            if v._type_ is c_uint8 and len(v) >= 16:
                r[clave] = texto(v)
            else:
                for i, x in enumerate(v):
                    marca = f"{clave}.{RUEDAS[i]}" if nombre == "mWheel" else f"{clave}{i + 1}"
                    r.update(aplanar(x, marca + ".") if isinstance(x, Structure) else {marca: _suelto(x, nombre)})
        else:
            r[clave] = _suelto(v, nombre)
    return r


def todo(leido):
    info, yo, t = leido
    return {**aplanar(info, "LMU.sesion."), **aplanar(yo, "LMU.clasificacion."), **aplanar(t, "LMU.coche.")}
