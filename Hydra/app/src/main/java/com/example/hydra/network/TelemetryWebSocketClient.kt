package com.example.hydra.network

import com.example.hydra.models.TelemetryFrame
import com.google.gson.Gson
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean

class TelemetryWebSocketClient(
    private var serverUrl: String = "ws://10.0.2.2:8000/ws/mobile",
    private val onConnectionChanged: (Boolean) -> Unit = {}
) {

    private val client = OkHttpClient.Builder()
        .readTimeout(0, TimeUnit.MILLISECONDS)
        .pingInterval(5, TimeUnit.SECONDS)
        .build()

    private val gson = Gson()
    private var webSocket: WebSocket? = null
    private val isConnected = AtomicBoolean(false)
    private val isStreaming = AtomicBoolean(false)

    private val scope = CoroutineScope(Dispatchers.IO)
    private var streamJob: Job? = null
    private var latestFrameProvider: (() -> TelemetryFrame)? = null

    fun setServerUrl(url: String) {
        this.serverUrl = url
    }

    fun setFrameProvider(provider: () -> TelemetryFrame) {
        this.latestFrameProvider = provider
    }

    fun connect() {
        if (isConnected.get()) return

        val request = Request.Builder().url(serverUrl).build()
        webSocket = client.newWebSocket(request, object : WebSocketListener() {
            override fun onOpen(ws: WebSocket, response: Response) {
                isConnected.set(true)
                onConnectionChanged(true)
            }

            override fun onClosed(ws: WebSocket, code: Int, reason: String) {
                isConnected.set(false)
                onConnectionChanged(false)
            }

            override fun onFailure(ws: WebSocket, t: Throwable, response: Response?) {
                isConnected.set(false)
                onConnectionChanged(false)
                // Retry connection after 3 seconds
                scope.launch {
                    delay(3000)
                    if (isStreaming.get() && !isConnected.get()) {
                        connect()
                    }
                }
            }
        })
    }

    fun startStreaming(intervalMs: Long = 500L) {
        isStreaming.set(true)
        connect()

        streamJob?.cancel()
        streamJob = scope.launch {
            while (isActive && isStreaming.get()) {
                if (isConnected.get()) {
                    val frame = latestFrameProvider?.invoke()
                    if (frame != null) {
                        val json = gson.toJson(frame)
                        webSocket?.send(json)
                    }
                }
                delay(intervalMs)
            }
        }
    }

    fun stopStreaming() {
        isStreaming.set(false)
        streamJob?.cancel()
        webSocket?.close(1000, "Streaming stopped by user")
        isConnected.set(false)
        onConnectionChanged(false)
    }

    fun sendSingleFrame(frame: TelemetryFrame) {
        if (isConnected.get()) {
            val json = gson.toJson(frame)
            webSocket?.send(json)
        }
    }
}
