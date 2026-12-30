
const API_URL = '/api/chat';
const REQUEST_TIMEOUT = 60000;

export async function sendMessage(message) {
    if (typeof message !== 'string' || !message.trim()) {
        throw new Error('Message cannot be empty.');
    }

    const controller = new AbortController();

    const timeoutId = setTimeout(
        () => controller.abort(),
        REQUEST_TIMEOUT
    );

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
            const details = data?.details || '';
            const error = data?.error || data?.detail || data?.message;

            throw new Error(
                [
                    `HTTP ${response.status}`,
                    error,
                    details
                ].filter(Boolean).join(': ')
            );
        }

        if (!data || typeof data.answer !== 'string') {
            throw new Error('Invalid response from /api/chat');
        }

        return data;

    } catch (error) {
        if (error.name === 'AbortError') {
            throw new Error(
                'Request timed out after 60 seconds.'
            );
        }

        throw error;

    } finally {
        clearTimeout(timeoutId);
    }
}
