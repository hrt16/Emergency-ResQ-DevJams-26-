package com.example.hydra.network

import android.util.Log
import com.example.hydra.models.EdgeTelemetryPayload
import com.example.hydra.models.EvacuationDirective
import com.example.hydra.models.TelemetryFrame
import com.google.gson.Gson
import com.google.gson.JsonObject
import com.google.gson.JsonParser
import kotlinx.coroutines.*
import okhttp3.*
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean

/**
 * Production-grade Real-Time Telemetry Streamer for Edge-to-Laptop Emergency Response.
 * Streams YOLO detections, tracked bounding boxes, and sensor metrics at 10–15 FPS (100ms interval)
 * over WebSockets, and handles bidirectional feedback for live Evacuation Directives.
 */
class TelemetryStreamer(
    private var serverUrl: String = "ws://10.0.2.2:8000/ws/mobile",
    private val onConnectionChanged: (Boolean) -> Unit = {},
    private val onDirectiveReceived: (EvacuationDirective) -> Unit = {}
) {
    private val TAG = "TelemetryStreamer"

    private val client = OkHttpClient.Builder()
        .readTimeout(0, TimeUnit.MILLISECONDS)
        .pingInterval(5, TimeUnit.SECONDS)
        .retryOnConnectionFailure(true)
        .build()

    private val gson = Gson()
    private var webSocket: WebSocket? = null
    private val isConnected = AtomicBoolean(false)
    private val isStreaming = AtomicBoolean(false)

    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())
    private var streamJob: Job? = null
    private var payloadProvider: (() -> EdgeTelemetryPayload)? = null

    fun setServerUrl(url: String) {
        this.serverUrl = url
        if (isConnected.get()) {
            reconnect()
        }
    }

    fun setPayloadProvider(provider: () -> EdgeTelemetryPayload) {
        this.payloadProvider = provider
    }

    fun connect() {
        if (isConnected.get()) return

        Log.d(TAG, "Connecting to emergency WebSocket: $serverUrl")
        val request = Request.Builder().url(serverUrl).build()

        webSocket = client.newWebSocket(request, object : WebSocketListener() {
            override fun onOpen(ws: WebSocket, response: Response) {
                Log.i(TAG, "Connected to Laptop Control Node at $serverUrl")
                isConnected.set(true)
                onConnectionChanged(true)
            }

            override fun onMessage(ws: WebSocket, text: String) {
                handleIncomingMessage(text)
            }

            override fun onClosed(ws: WebSocket, code: Int, reason: String) {
                Log.i(TAG, "WebSocket Closed: $code / $reason")
                isConnected.set(false)
                onConnectionChanged(false)
            }

            override fun onFailure(ws: WebSocket, t: Throwable, response: Response?) {
                Log.w(TAG, "WebSocket Failure: ${t.message}. Retrying in 2s...")
                isConnected.set(false)
                onConnectionChanged(false)

                scope.launch {
                    delay(2000)
                    if (isStreaming.get() && !isConnected.get()) {
                        connect()
                    }
                }
            }
        })
    }

    private fun handleIncomingMessage(jsonText: String) {
        try {
            val jsonObject = JsonParser.parseString(jsonText).asJsonObject

            // Handle evacuation directive or tactical brief broadcast
            if (jsonObject.has("warning_level") || jsonObject.has("rescue_path") || jsonObject.has("actionable_instructions")) {
                val directive = gson.fromJson(jsonObject, EvacuationDirective::class.java)
                onDirectiveReceived(directive)
                Log.d(TAG, "Received Evacuation Directive: ${directive.warningLevel} - ${directive.actionableInstructions}")
            } else if (jsonObject.has("event_type") && jsonObject.get("event_type").asString == "evacuation_update") {
                val dataObj = jsonObject.getAsJsonObject("data")
                val directive = gson.fromJson(dataObj, EvacuationDirective::class.java)
                onDirectiveReceived(directive)
            }
        } catch (e: Exception) {
            Log.v(TAG, "Non-directive server message received: ${e.message}")
        }
    }

    /**
     * Starts continuous high-frequency streaming at the configured interval (e.g. 100ms = 10 FPS).
     */
    fun startStreaming(intervalMs: Long = 100L) {
        isStreaming.set(true)
        connect()

        streamJob?.cancel()
        streamJob = scope.launch {
            while (isActive && isStreaming.get()) {
                if (isConnected.get()) {
                    val payload = payloadProvider?.invoke()
                    if (payload != null) {
                        val json = gson.toJson(payload)
                        webSocket?.send(json)
                    }
                }
                delay(intervalMs)
            }
        }
    }

    fun sendImmediatePayload(payload: EdgeTelemetryPayload) {
        if (isConnected.get()) {
            val json = gson.toJson(payload)
            webSocket?.send(json)
        }
    }

    fun stopStreaming() {
        isStreaming.set(false)
        streamJob?.cancel()
        webSocket?.close(1000, "Streaming stopped by edge user")
        isConnected.set(false)
        onConnectionChanged(false)
    }

    fun reconnect() {
        stopStreaming()
        scope.launch {
            delay(500)
            startStreaming()
        }
    }

    fun isOnline(): Boolean = isConnected.get()
}
