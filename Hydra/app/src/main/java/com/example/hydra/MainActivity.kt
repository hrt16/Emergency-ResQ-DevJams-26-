package com.example.hydra

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.compose.runtime.*
import androidx.core.content.ContextCompat
import com.example.hydra.audio.CashLogicManager
import com.example.hydra.models.*
import com.example.hydra.network.TelemetryStreamer
import com.example.hydra.ui.CameraDetectionScreen
import com.example.hydra.ui.theme.HydraTheme
import com.example.hydra.vision.EmergencyVisionDetector
import com.example.hydra.vision.ObjectTracker
import java.util.Locale
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicBoolean

class MainActivity : ComponentActivity() {

    private lateinit var emergencyVisionDetector: EmergencyVisionDetector
    private lateinit var objectTracker: ObjectTracker
    private lateinit var cashLogicManager: CashLogicManager
    private lateinit var telemetryStreamer: TelemetryStreamer
    private var speechRecognizer: SpeechRecognizer? = null
    private lateinit var cameraExecutor: ExecutorService
    private val isStreamingActive = AtomicBoolean(false)
    private var currentNodeIdValue = "N-104"
    private var currentServerIp = "172.20.10.5:8000"

    private var latestSurfaceProvider: Preview.SurfaceProvider? = null
    private var onDetectionsCallback: ((List<BoundingBox>) -> Unit)? = null

    private val permissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { permissions ->
        val cameraGranted = permissions[Manifest.permission.CAMERA] ?: false
        val audioGranted = permissions[Manifest.permission.RECORD_AUDIO] ?: false
        if (cameraGranted) {
            latestSurfaceProvider?.let { provider ->
                onDetectionsCallback?.let { callback ->
                    startCamera(provider, callback)
                }
            }
        } else {
            Toast.makeText(this, "Camera permission is required for Edge AI detection", Toast.LENGTH_LONG).show()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        checkAndRequestPermissions()

        emergencyVisionDetector = EmergencyVisionDetector(this)
        objectTracker = ObjectTracker()
        cameraExecutor = Executors.newSingleThreadExecutor()

        setContent {
            HydraTheme {
                var currentNodeId by remember { mutableStateOf("N-104") }
                var serverIp by remember { mutableStateOf("172.20.10.5:8000") }
                var isConnected by remember { mutableStateOf(false) }
                var isStreaming by remember { mutableStateOf(false) }
                var detectedBoxes by remember { mutableStateOf<List<BoundingBox>>(emptyList()) }
                var audioState by remember { mutableStateOf(AudioState()) }
                var evacuationDirective by remember {
                    mutableStateOf(
                        EvacuationDirective(
                            warningLevel = "ALL_CLEAR",
                            rescuePath = listOf("N-104", "N-105", "N-107"),
                            actionableInstructions = "System standby. Monitoring emergency channels."
                        )
                    )
                }

                // Initialize services and streaming hooks
                LaunchedEffect(Unit) {
                    cashLogicManager = CashLogicManager(
                        onPromptRequired = { _, _ -> },
                        onStateUpdated = { newState ->
                            audioState = newState
                        }
                    )

                    telemetryStreamer = TelemetryStreamer(
                        serverUrl = "ws://$serverIp/ws/mobile",
                        onConnectionChanged = { connected ->
                            isConnected = connected
                        },
                        onDirectiveReceived = { directive ->
                            evacuationDirective = directive
                        }
                    )

                    telemetryStreamer.setPayloadProvider {
                        val humanCount = objectTracker.getHumanCount()
                        val fireDetected = objectTracker.isFireDetected()
                        val smokeDetected = objectTracker.isSmokeDetected()

                        val detectionItems = detectedBoxes.map { box ->
                            DetectionItem(
                                className = box.className,
                                confidence = box.confidence,
                                bbox = listOf(box.xmin, box.ymin, box.xmax, box.ymax),
                                trackId = box.trackId
                            )
                        }

                        EdgeTelemetryPayload(
                            nodeId = currentNodeId,
                            timestamp = System.currentTimeMillis() / 1000,
                            zoneId = "Zone-$currentNodeId",
                            metrics = EdgeMetrics(
                                humanCount = humanCount,
                                fireDetected = fireDetected,
                                smokeDetected = smokeDetected
                            ),
                            detections = detectionItems,
                            audioState = audioState
                        )
                    }
                }

                CameraDetectionScreen(
                    currentNodeId = currentNodeId,
                    onNodeIdChanged = {
                        currentNodeId = it
                        currentNodeIdValue = it
                    },
                    serverIp = serverIp,
                    onServerIpChanged = {
                        serverIp = it
                        currentServerIp = it
                        telemetryStreamer.setServerUrl("ws://$serverIp/ws/mobile")
                    },
                    isConnected = isConnected,
                    isStreaming = isStreaming,
                    onToggleStreaming = {
                        if (isStreaming) {
                            telemetryStreamer.stopStreaming()
                            isStreaming = false
                            isStreamingActive.set(false)
                        } else {
                            telemetryStreamer.startStreaming(intervalMs = 100L) // 10 FPS
                            isStreaming = true
                            isStreamingActive.set(true)
                        }
                    },
                    detectedBoxes = detectedBoxes,
                    audioState = audioState,
                    evacuationDirective = evacuationDirective,
                    onVoiceDictateClicked = {
                        startVoiceListening { transcript ->
                            cashLogicManager.processAudioTranscript(transcript)
                        }
                    },
                    onResolveCashPrompt = { chosenMode ->
                        cashLogicManager.resolveUserPrompt(chosenMode)
                    },
                    onSurfaceProviderReady = { surfaceProvider ->
                        startCamera(surfaceProvider) { trackedBoxes ->
                            detectedBoxes = trackedBoxes
                        }
                    },
                    isModelReady = true
                )
            }
        }
    }

    private fun startCamera(surfaceProvider: Preview.SurfaceProvider, onDetections: (List<BoundingBox>) -> Unit) {
        this.latestSurfaceProvider = surfaceProvider
        this.onDetectionsCallback = onDetections

        if (ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
            checkAndRequestPermissions()
            return
        }

        val cameraProviderFuture = ProcessCameraProvider.getInstance(this)
        cameraProviderFuture.addListener({
            try {
                val cameraProvider = cameraProviderFuture.get()

                val targetResolution = android.util.Size(1280, 720)

                val preview = Preview.Builder()
                    .setTargetResolution(targetResolution)
                    .build().also {
                        it.setSurfaceProvider(surfaceProvider)
                    }

                val imageAnalysis = ImageAnalysis.Builder()
                    .setTargetResolution(targetResolution)
                    .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                    .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888)
                    .build()
                    .also {
                        it.setAnalyzer(cameraExecutor) { imageProxy ->
                            try {
                                val bitmap = imageProxy.toBitmap()
                                emergencyVisionDetector.processFrame(bitmap) { rawDetections ->
                                    // Apply dynamic Multi-Object Tracking across frames with 3-frame hazard filter
                                    val trackedBoxes = objectTracker.update(rawDetections)
                                    runOnUiThread {
                                        onDetections(trackedBoxes)
                                    }
                                }
                            } catch (e: Exception) {
                                android.util.Log.w("MainActivity", "Frame processing error: ${e.message}")
                            } finally {
                                imageProxy.close()
                            }
                        }
                    }

                val cameraSelector = if (cameraProvider.hasCamera(CameraSelector.DEFAULT_BACK_CAMERA)) {
                    CameraSelector.DEFAULT_BACK_CAMERA
                } else if (cameraProvider.hasCamera(CameraSelector.DEFAULT_FRONT_CAMERA)) {
                    CameraSelector.DEFAULT_FRONT_CAMERA
                } else {
                    CameraSelector.DEFAULT_BACK_CAMERA
                }

                cameraProvider.unbindAll()
                cameraProvider.bindToLifecycle(
                    this, cameraSelector, preview, imageAnalysis
                )
            } catch (e: Exception) {
                android.util.Log.e("MainActivity", "Failed to bind camera lifecycle: ${e.message}", e)
            }
        }, ContextCompat.getMainExecutor(this))
    }

    private fun checkAndRequestPermissions() {
        val permissions = arrayOf(
            Manifest.permission.CAMERA,
            Manifest.permission.RECORD_AUDIO,
            Manifest.permission.ACCESS_FINE_LOCATION
        )
        val missing = permissions.filter {
            ContextCompat.checkSelfPermission(this, it) != PackageManager.PERMISSION_GRANTED
        }
        if (missing.isNotEmpty()) {
            permissionLauncher.launch(missing.toTypedArray())
        }
    }

    private fun startVoiceListening(onResult: (String) -> Unit) {
        if (SpeechRecognizer.isRecognitionAvailable(this)) {
            speechRecognizer?.destroy()
            speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this)
            val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale.getDefault())
            }
            speechRecognizer?.setRecognitionListener(object : RecognitionListener {
                override fun onResults(results: Bundle?) {
                    val matches = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    if (!matches.isNullOrEmpty()) {
                        onResult(matches[0])
                    }
                }
                override fun onReadyForSpeech(params: Bundle?) {}
                override fun onBeginningOfSpeech() {}
                override fun onRmsChanged(rmsdB: Float) {}
                override fun onBufferReceived(buffer: ByteArray?) {}
                override fun onEndOfSpeech() {}
                override fun onError(error: Int) {
                    Toast.makeText(this@MainActivity, "Voice capture error: $error", Toast.LENGTH_SHORT).show()
                }
                override fun onPartialResults(partialResults: Bundle?) {}
                override fun onEvent(eventType: Int, params: Bundle?) {}
            })
            speechRecognizer?.startListening(intent)
        } else {
            // Fallback for emulator testing
            onResult("Aaj 300 rupaye cash mila")
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        speechRecognizer?.destroy()
        if (::emergencyVisionDetector.isInitialized) {
            emergencyVisionDetector.release()
        }
        if (::cameraExecutor.isInitialized) {
            cameraExecutor.shutdown()
        }
        if (::telemetryStreamer.isInitialized) {
            telemetryStreamer.stopStreaming()
        }
    }
}