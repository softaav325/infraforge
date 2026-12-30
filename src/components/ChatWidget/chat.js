
import { sendMessage } from './api.js';

export const initChat = () => {
    const widgetButton = document.getElementById('chat-widget-button');
    const chatWindow = document.getElementById('chat-window');
    const closeButton = document.getElementById('chat-close-button');
    const messagesContainer = document.getElementById('chat-messages');
    const inputForm = document.getElementById('chat-input-form');
    const inputField = document.getElementById('chat-input-field');
    const sendButton = document.getElementById('chat-send-button');

    if (
        !widgetButton ||
        !chatWindow ||
        !messagesContainer ||
        !inputForm ||
        !inputField
    ) {
        return;
    }

    // Prevent duplicate event listeners.
    if (widgetButton.dataset.initialized === 'true') {
        return;
    }

    widgetButton.dataset.initialized = 'true';

    let isLoading = false;

    // --------------------------------------------------
    // CHAT WINDOW
    // --------------------------------------------------

    const openChat = () => {
        chatWindow.style.display = 'flex';

        setTimeout(() => {
            inputField.focus();
        }, 100);
    };

    const closeChat = () => {
        chatWindow.style.display = 'none';
    };

    const toggleChat = () => {
        const isHidden = chatWindow.style.display === 'none';

        if (isHidden) {
            openChat();
        } else {
            closeChat();
        }
    };

    widgetButton.addEventListener('click', toggleChat);

    closeButton?.addEventListener('click', closeChat);

    // --------------------------------------------------
    // MESSAGES
    // --------------------------------------------------

    const scrollToBottom = () => {
        messagesContainer.scrollTo({
            top: messagesContainer.scrollHeight,
            behavior: 'smooth'
        });
    };

    const addMessage = (text, sender) => {
        const messageDiv = document.createElement('div');

        messageDiv.className = `message ${sender}`;
        messageDiv.textContent = text;

        messagesContainer.appendChild(messageDiv);

        scrollToBottom();

        return messageDiv;
    };

    // --------------------------------------------------
    // LOADING INDICATOR
    // --------------------------------------------------

    const setLoading = (loading) => {
        isLoading = loading;

        const existingLoader = document.getElementById('chat-loading');

        if (loading && !existingLoader) {
            const loadingDiv = document.createElement('div');

            loadingDiv.id = 'chat-loading';
            loadingDiv.className = 'message bot loading';

            loadingDiv.innerHTML = `
                <span class="typing-indicator" aria-label="AI is typing">
                    <span></span>
                    <span></span>
                    <span></span>
                </span>
            `;

            messagesContainer.appendChild(loadingDiv);

            scrollToBottom();
        }

        if (!loading && existingLoader) {
            existingLoader.remove();
        }

        if (sendButton) {
            sendButton.disabled = loading;
        }

        inputField.disabled = loading;
    };

    // --------------------------------------------------
    // SEND MESSAGE
    // --------------------------------------------------

    const handleSend = async (event) => {
        event.preventDefault();

        if (isLoading) return;

        const text = inputField.value.trim();

        if (!text) return;

        addMessage(text, 'user');

        inputField.value = '';

        setLoading(true);

        try {
            const data = await sendMessage(text);

            if (data?.answer) {
                addMessage(data.answer, 'bot');
            } else {
                addMessage(
                    'Не удалось получить ответ. Попробуйте ещё раз.',
                    'bot'
                );
            }
        } catch (error) {
            console.error('InfraForge Chat error:', error);

            addMessage(
                'Не удалось связаться с AI Assistant. Попробуйте позже.',
                'bot'
            );
        } finally {
            setLoading(false);

            if (chatWindow.style.display !== 'none') {
                inputField.focus();
            }
        }
    };

    inputForm.addEventListener('submit', handleSend);
};
