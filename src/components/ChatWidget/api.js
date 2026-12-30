
const API_URL = '/api/chat';
const REQUEST_TIMEOUT = 60000; // 60 seconds

/**
 * Sends a message to the AI chat backend.
 *
 * @param {string} message
 * @returns {Promise<Object>}
 */
export async function sendMessage(message) {
    if (typeof message !== 'string' || !message.trim()) {
        throw new Error('Message cannot be empty.');
    }

    const controller = new AbortController();

    const timeoutId = setTimeout(() => {
        controller.abort();
    }, REQUEST_TIMEOUT);

    try {
        const response = await fetch(API_URL, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            body: JSON.stringify({
                message: message.trim()
            }),
            signal: controller.signal
        });

        const data = await response.json().catch(() => null);

        if (!response.ok) {
            const errorMessage =
                data?.error ||
                data?.detail ||
                data?.message ||
                `Server error (${response.status})`;

            throw new Error(errorMessage);
        }

        if (!data || typeof data.answer !== 'string') {
            throw new Error('Invalid response received from AI backend.');
        }

        return data;

    } catch (error) {
        if (error.name === 'AbortError') {
            throw new Error(
                'AI response timed out. Please try again.'
            );
        }

        if (error instanceof TypeError) {
            throw new Error(
                'Unable to connect to the AI service. Check your connection.'
            );
        }

        throw error;

    } finally {
        clearTimeout(timeoutId);
    }
}
