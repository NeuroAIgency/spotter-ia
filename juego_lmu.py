from ctypes import *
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

if __name__ == "__main__":
    # Hace de Le Mans Ultimate: publica su memoria. Se ejecuta con una copia de python llamada «Le Mans Ultimate.exe».
    import mmap, time, math
    print("Spotter lmu tam", sizeof(SharedMemoryObjectOut), flush=True)
    M = mmap.mmap(-1, sizeof(SharedMemoryObjectOut), tagname="LMU_Data"); d = SharedMemoryObjectOut.from_buffer(M)
    # SimHub no se cree que el juego esté en marcha sin la memoria del complemento antiguo, aunque los datos los saque de la nueva.
    VIEJAS = [mmap.mmap(-1, 4_000_000, tagname="$rFactor2SMMP_" + n + "$") for n in ("Telemetry", "Scoring", "Rules", "Extended", "ForceFeedback", "Graphics")]; vez = 0
    def pon(a, s):
        for i, b in enumerate(s.encode()[:len(a) - 1] + b"\0"): a[i] = b
    import http.server, json, threading
    nodo = lambda p: {"WNV_SKY": {"currentValue": 1}, "WNV_TEMPERATURE": {"currentValue": 20}, "WNV_RAIN_CHANCE": {"currentValue": p}}
    RUTAS = {"/rest/garage/UIScreen/DriverHandOffStintEnd": {"wearables": {"body": {"aero": .12}, "brakes": [.0321, .0318, .0295, .0297], "suspension": [0, .031, 0, 0]}}, "/rest/strategy/pitstop-estimate": {"total": 41.6, "damage": 12.2}, "/rest/sessions/weather": {"RACE": dict(zip(("START", "NODE_25", "NODE_50", "NODE_75", "FINISH"), map(nodo, (10, 25, 60, 85, 40))))}}
    class Q(http.server.BaseHTTPRequestHandler):
        def do_GET(q): b = json.dumps(RUTAS[q.path]).encode() if q.path in RUTAS else b"no"; q.send_response(200 if q.path in RUTAS else 404); q.send_header("Content-Length", str(len(b))); q.end_headers(); q.wfile.write(b)
        def log_message(q, *a): pass
    threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 6397), Q).serve_forever, daemon=True).start()
    LARGO, t0 = 5000.0, time.time(); g, s, v = d.generic, d.scoring.scoringInfo, d.telemetry
    d.generic.gameVersion = 13; pon(s.mTrackName, "Circuit de Barcelona"); s.mSession = 10; s.mMaxLaps = 20; s.mTrackGripLevel = 3; s.mTrackLimitsStepsPerPenalty = 12; s.mTrackLimitsStepsPerPoint = 4; s.mEndET = 0; s.mLapDist = LARGO; s.mNumVehicles = 2; s.mGamePhase = 5; s.mInRealtime = 1; pon(s.mPlayerName, "Hidrx"); s.mAmbientTemp = 22; s.mRaining = 0.5; s.mDarkCloud = 0.8; s.mMinPathWetness = 0.3; s.mMaxPathWetness = 0.6; s.mAvgPathWetness = 0.45; s.mTrackTemp = 30; s.mSessionTimeRemaining = 3000
    v.activeVehicles = 2; v.playerVehicleIdx = 0; v.playerHasVehicle = 1
    while time.time() - t0 < 110:
        vez += 1
        t = time.time() - t0; dist = 62.0 * t; vuelta = int(dist // LARGO); s.mCurrentET = t
        for k in (0, 1):
            x, y = v.telemInfo[k], d.scoring.vehScoringInfo[k]; x.mID = y.mID = 7 + k; nombre = ("Hidrx Racing 2025 #27:LM", "Otro Equipo 2025 #8:LM")[k]; pon(x.mVehicleName, nombre); pon(y.mVehicleName, nombre); pon(x.mTrackName, "Circuit de Barcelona"); pon(y.mDriverName, ("Hidrx", "Rival")[k]); pon(y.mVehicleClass, "GT3"); y.mIsPlayer = 1 - k; y.mPlace = 1 + k
            m = dist - 60 * k; y.mLapDist = m % LARGO; y.mTotalLaps = max(0, int(m // LARGO)); x.mLapNumber = y.mTotalLaps; x.mElapsedTime = t; x.mDeltaTime = .01; x.mLapStartET = y.mLapStartET = y.mTotalLaps * LARGO / 62; x.mPos.x = y.mPos.x = 800 * math.cos(m / 796); x.mPos.z = y.mPos.z = 800 * math.sin(m / 796); x.mLocalVel.z = y.mLocalVel.z = -62.0
            for q, f in ((0, (1, 0, 0)), (1, (0, 1, 0)), (2, (0, 0, 1))): x.mOri[q].x, x.mOri[q].y, x.mOri[q].z = f
            parado = 60 < t < 75; x.mGear = 4; x.mEngineRPM = 0 if parado else 6500; x.mEngineMaxRPM = 8000; x.mEngineWaterTemp = 88; x.mEngineOilTemp = 95; x.mUnfilteredThrottle = x.mFilteredThrottle = .8; x.mUnfilteredSteering = .35 * math.sin(t); x.mFuel = 60 - dist / LARGO * 3; x.mFuelCapacity = 100; x.mIgnitionStarter = 1; x.mVirtualEnergy = .9 - dist / LARGO * .095; x.mMaxGears = 6; x.mVisualSteeringWheelRange = 540; x.mPhysicalSteeringWheelRange = 540; x.mRearBrakeBias = .45
            for c_, a_, b_ in (("mTC", 5, 11), ("mTCSlip", 4, 11), ("mTCCut", 6, 11), ("mABS", 8, 11), ("mMotorMap", 1, 3), ("mMigration", 2, 8), ("mFrontAntiSway", 3, 5), ("mRearAntiSway", 0, 5)): setattr(x, c_, a_); setattr(x, c_ + "Max", b_)
            x.mBatteryChargeFraction, x.mElectricBoostMotorState, x.mRegen, x.mElectricBoostMotorTemperature = .71, 3, 142.6, 78.4; x.mTrackLimitsSteps = 0 if t < 35 else 7 if t < 55 else 11
            for w in range(4): x.mWheel[w].mOptimalTemp = 90; x.mWheel[w].mCompoundType = 1; x.mWheel[w].mRideHeight = .052
            if t > 40 and not k: x.mDentSeverity[2] = 2; x.mWheel[1].mFlat = 1
            y.mNumPenalties = 1 if t > 50 and not k else 0; y.mBestLapTime = y.mLastLapTime = 80.6 if y.mTotalLaps else -1
            for w in range(4): r = x.mWheel[w]; r.mPressure = 180; r.mBrakeTemp = 673; r.mWear = .9; r.mTireLoad = 3500; r.mGripFract = .5; r.mTireCarcassTemperature = 353; r.mStaticUndeflectedRadius = 34; r.mRotation = -180; [r.mTemperature.__setitem__(i, 358) for i in range(3)]; [r.mTireInnerLayerTemperature.__setitem__(i, 356) for i in range(3)]
        # La antigua lleva lo mismo: telemetría y clasificación con los mismos registros, cada una con su cabecera.
        cab = vez.to_bytes(4, "little"); tel = cab * 2 + (0).to_bytes(4, "little") + (2).to_bytes(4, "little") + bytes(v.telemInfo[0]) + bytes(v.telemInfo[1]); sco = cab * 2 + (0).to_bytes(4, "little") + bytes(s)[:548] + bytes(d.scoring.vehScoringInfo[0]) + bytes(d.scoring.vehScoringInfo[1])
        for v_, b_ in zip(VIEJAS, (tel, sco, cab * 2, cab * 2, b"", b"")): v_[0:len(b_)] = b_
        time.sleep(.01)
