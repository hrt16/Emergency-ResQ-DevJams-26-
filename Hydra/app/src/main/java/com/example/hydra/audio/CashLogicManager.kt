package com.example.hydra.audio

import com.example.hydra.models.AudioState
import java.util.regex.Pattern

/**
 * Manages audio transcript processing and enforces the Cash-Rule Logic.
 *
 * Rule:
 * In store/merchant monitoring or cash transaction modes, if an event involves a transaction,
 * the user MUST explicitly dictate "cash" or "nakad" (e.g., "Aaj 300 rupaye cash mila").
 * If the audio input lacks explicit cash confirmation, the system automatically triggers an
 * interactive prompt asking: "Was this transaction received in Cash or UPI?"
 */
class CashLogicManager(
    private val onPromptRequired: (promptQuestion: String, transcript: String) -> Unit,
    private val onStateUpdated: (AudioState) -> Unit
) {

    private var currentState = AudioState()

    // Regex patterns for explicit cash keywords in Hindi and English
    private val cashKeywordPattern = Pattern.compile(
        "\\b(cash|nakad|nakad payment|rokad|roka|cash mila|cash diya)\\b",
        Pattern.CASE_INSENSITIVE
    )

    // Regex to detect financial/transaction activity mentions (rupees, amount, payment, etc.)
    private val transactionActivityPattern = Pattern.compile(
        "\\b(rupaye|rupees|rs|rs\\.|inr|payment|paisa|paise|billi?ng|hisab|received|mila|diya|lena|dena|kharcha)\\b",
        Pattern.CASE_INSENSITIVE
    )

    fun processAudioTranscript(transcript: String): AudioState {
        val trimmed = transcript.trim()
        if (trimmed.isEmpty()) {
            currentState = AudioState()
            onStateUpdated(currentState)
            return currentState
        }

        val hasExplicitCash = cashKeywordPattern.matcher(trimmed).find()
        val hasTransactionContext = transactionActivityPattern.matcher(trimmed).find()

        if (hasExplicitCash) {
            // Explicit cash keyword confirmed
            currentState = AudioState(
                transcript = trimmed,
                isCashConfirmed = true,
                promptTriggered = false,
                paymentMode = "CASH"
            )
        } else if (hasTransactionContext) {
            // Transaction event detected but lacks explicit "cash" / "nakad" -> trigger interactive prompt!
            currentState = AudioState(
                transcript = trimmed,
                isCashConfirmed = false,
                promptTriggered = true,
                paymentMode = "UNSPECIFIED"
            )
            onPromptRequired("Was this transaction received in Cash or UPI?", trimmed)
        } else {
            // General background audio or non-transaction speech
            currentState = AudioState(
                transcript = trimmed,
                isCashConfirmed = false,
                promptTriggered = false,
                paymentMode = "UNSPECIFIED"
            )
        }

        onStateUpdated(currentState)
        return currentState
    }

    /**
     * Called when the user clicks Cash or UPI on the interactive confirmation dialog.
     */
    fun resolveUserPrompt(selectedMode: String) {
        val mode = selectedMode.uppercase()
        currentState = currentState.copy(
            isCashConfirmed = (mode == "CASH"),
            promptTriggered = false,
            paymentMode = mode
        )
        onStateUpdated(currentState)
    }

    fun getCurrentState(): AudioState = currentState
}
