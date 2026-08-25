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
import androidx.compose.runtime.*
import androidx.core.content.ContextCompat
import com.example.hydra.audio.CashLogicManager
import com.example.hydra.models.AudioState
import com.example.hydra.models.BoundingBox
import com.example.hydra.models.TelemetryFrame
import com.example.hydra.network.TelemetryWebSocketClient
import com.example.hydra.ui.CameraDetectionScreen
import com.example.hydra.ui.theme.HydraTheme
import com.example.hydra.vision.YoloDetector
import java.util.Locale

class MainActivity : ComponentActivity() {

    private lateinit var yoloDetector: YoloDetector
    private lateinit var cashLogicManager: CashLogicManager
    private lateinit var webSocketClient: TelemetryWebSocketClient
    private var speechRecognizer: SpeechRecognizer? = null

    private val permissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { permissions ->
        val cameraGranted = permissions[Manifest.permission.CAMERA] ?: false
        val audioGranted = permissions[Manifest.permission.RECORD_AUDIO] ?: false
        if (!cameraGranted || !audioGranted) {
            Toast.makeText(this, "Camera and Audio permissions are required for Emergency Edge AI", Toast.LENGTH_LONG).show()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        checkAndRequestPermissions()

        yoloDetector = YoloDetector(this)
        webSocketClient = TelemetryWebSocketClient()

        setContent {
            HydraTheme {
                var currentNodeId by remember { mutableStateOf("N-104") }
                var isConnected by remember { mutableStateOf(false) }
                var isStreaming by remember { mutableStateOf(false) }
                var detectedBoxes by remember { mutableStateOf<List<BoundingBox>>(emptyList()) }
                var audioState by remember { mutableStateOf(AudioState()) }

                // Initialize CashLogicManager with state hooks
                LaunchedEffect(Unit) {
                    cashLogicManager = CashLogicManager(
                        onPromptRequired = { _, _ -> },
                        onStateUpdated = { newState ->
                            audioState = newState
                        }
                    )

                    webSocketClient = TelemetryWebSocketClient(
                        onConnectionChanged = { connected ->
                            isConnected = connected
                        }
                    )

                    webSocketClient.setFrameProvider {
                        val humanCount = detectedBoxes.count { it.className == "human" }
                        val fireDetected = detectedBoxes.any { it.className == "fire" }
                        val smokeDetected = detectedBoxes.any { it.className == "smoke" }

                        TelemetryFrame(
                            deviceId = "android-node-01",
                            nodeId = currentNodeId,
                            personDetected = humanCount > 0,
                            personCount = humanCount,
                            fireDetected = fireDetected,
                            smokeDetected = smokeDetected,
                            fallDetected = false,
                            motionSpeed = 1.2f,
                            cameraLabels = detectedBoxes.map { it.className }.distinct(),
                            detectionConfidence = if (detectedBoxes.isNotEmpty()) detectedBoxes.maxOf { it.confidence } else 0.9f,
                            boundingBoxes = detectedBoxes,
                            audioState = audioState
                        )
                    }
                }

                CameraDetectionScreen(
                    currentNodeId = currentNodeId,
                    onNodeIdChanged = { currentNodeId = it },
                    isConnected = isConnected,
                    isStreaming = isStreaming,
                    onToggleStreaming = {
                        if (isStreaming) {
                            webSocketClient.stopStreaming()
                            isStreaming = false
                        } else {
                            webSocketClient.startStreaming(500L)
                            isStreaming = true
                        }
                    },
                    detectedBoxes = detectedBoxes,
                    audioState = audioState,
                    onVoiceDictateClicked = {
                        startVoiceListening { transcript ->
                            cashLogicManager.processAudioTranscript(transcript)
                        }
                    },
                    onResolveCashPrompt = { chosenMode ->
                        cashLogicManager.resolveUserPrompt(chosenMode)
                    }
                )
            }
        }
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
            // Fallback for testing on emulators
            onResult("Aaj 300 rupaye cash mila")
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        speechRecognizer?.destroy()
        webSocketClient.stopStreaming()
    }
}