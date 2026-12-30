
import React, { useEffect } from 'react';
import './ChatWidget.css';
import { initChat } from './chat.js';

const ChatWidget = () => {
    useEffect(() => {
        if (document.getElementById('chat-widget')) {
            return;
        }

        const widgetHTML = `
            <div id="chat-widget">

                <!-- Floating launcher -->
                <button
                    id="chat-widget-button"
                    type="button"
                    aria-label="Open InfraForge AI Assistant"
                    aria-controls="chat-window"
                    aria-expanded="false"
                >
                    <span class="launcher-glow"></span>
                    <svg class="launcher-icon icon-chat" viewBox="0 0 24 24" fill="none">
                        <path d="M20 11.5a7.5 7.5 0 0 1-7.5 7.5H5l1.5-3.5A7.5 7.5 0 1 1 20 11.5Z"
                            stroke="currentColor" stroke-width="1.7"
                            stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M8.5 11.5h7M8.5 8.5h4"
                            stroke="currentColor" stroke-width="1.7"
                            stroke-linecap="round"/>
                    </svg>
                    <svg class="launcher-icon icon-close" viewBox="0 0 24 24" fill="none">
                        <path d="m18 6-12 12M6 6l12 12"
                            stroke="currentColor" stroke-width="2"
                            stroke-linecap="round"/>
                    </svg>
                    <span class="launcher-label">Ask AI</span>
                </button>

                <!-- Chat window -->
                <section
                    id="chat-window"
                    role="dialog"
                    aria-label="InfraForge Kubernetes AI Assistant"
                    aria-modal="false"
                    style="display: none;"
                >

                    <div class="chat-top-accent"></div>

                    <!-- Header -->
                    <header id="chat-header">
                        <div class="chat-brand">
                            <div class="chat-avatar">
                                <svg viewBox="0 0 32 32" fill="none">
                                    <path d="M16 3.5 27 9.75v12.5L16 28.5 5 22.25V9.75L16 3.5Z"
                                        stroke="currentColor" stroke-width="1.5"/>
                                    <path d="m16 9 6 3.5v7L16 23l-6-3.5v-7L16 9Z"
                                        stroke="currentColor" stroke-width="1.5"/>
                                    <path d="M16 9v14M10 12.5l12 7M22 12.5l-12 7"
                                        stroke="currentColor" stroke-width="1.2"
                                        opacity=".7"/>
                                </svg>
                            </div>

                            <div class="chat-heading">
                                <div class="chat-title-row">
                                    <span class="chat-title">InfraForge AI</span>
                                    <span class="chat-version">RAG</span>
                                </div>
                                <div class="chat-status">
                                    <span class="status-dot"></span>
                                    Kubernetes Assistant
                                </div>
                            </div>
                        </div>

                        <div class="chat-header-actions">
                            <button
                                id="chat-close-button"
                                type="button"
                                aria-label="Close chat"
                            >
                                <svg viewBox="0 0 24 24" fill="none">
                                    <path d="m18 6-12 12M6 6l12 12"
                                        stroke="currentColor" stroke-width="1.8"
                                        stroke-linecap="round"/>
                                </svg>
                            </button>
                        </div>
                    </header>

                    <!-- Messages -->
                    <div id="chat-messages">

                        <div class="chat-welcome">
                            <div class="welcome-orb">
                                <div class="welcome-orb-inner">
                                    <svg viewBox="0 0 32 32" fill="none">
                                        <path d="M16 4 27 10.25v11.5L16 28 5 21.75v-11.5L16 4Z"
                                            stroke="currentColor" stroke-width="1.5"/>
                                        <path d="m16 10 5 3v6l-5 3-5-3v-6l5-3Z"
                                            stroke="currentColor" stroke-width="1.5"/>
                                    </svg>
                                </div>
                            </div>

                            <span class="welcome-eyebrow">YOUR INFRASTRUCTURE COPILOT</span>

                            <h3>Build. Deploy.<br/><span>Scale with confidence.</span></h3>

                            <p>
                                Ask me anything about Kubernetes.
                                I'll find answers in the official documentation.
                            </p>

                            <div class="welcome-topics">
                                <span>⌘ Pods</span>
                                <span>⌘ Networking</span>
                                <span>⌘ Storage</span>
                            </div>
                        </div>

                    </div>

                    <!-- Input -->
                    <div class="chat-composer-area">
                        <form id="chat-input-form">
                            <input
                                type="text"
                                id="chat-input-field"
                                placeholder="Ask about Kubernetes..."
                                autocomplete="off"
                                aria-label="Your question"
                                required
                            />

                            <button
                                type="submit"
                                id="chat-send-button"
                                aria-label="Send message"
                            >
                                <svg viewBox="0 0 24 24" fill="none">
                                    <path d="M21 3 10.5 13.5"
                                        stroke="currentColor" stroke-width="1.8"
                                        stroke-linecap="round" stroke-linejoin="round"/>
                                    <path d="m21 3-6.5 18-4-7.5L3 9.5 21 3Z"
                                        stroke="currentColor" stroke-width="1.8"
                                        stroke-linecap="round" stroke-linejoin="round"/>
                                </svg>
                            </button>
                        </form>

                        <div class="composer-footer">
                            <span>
                                <svg viewBox="0 0 16 16" fill="none">
                                    <path d="M8 1.5 13 3.5v4c0 3-2.1 5.3-5 7-2.9-1.7-5-4-5-7v-4l5-2Z"
                                        stroke="currentColor" stroke-width="1.2"
                                        stroke-linejoin="round"/>
                                    <path d="m5.8 7.8 1.5 1.5 3-3"
                                        stroke="currentColor" stroke-width="1.2"
                                        stroke-linecap="round" stroke-linejoin="round"/>
                                </svg>
                                Documentation-grounded answers
                            </span>
                            <span>Powered by InfraForge</span>
                        </div>
                    </div>

                </section>
            </div>
        `;

        const container = document.createElement('div');
        container.innerHTML = widgetHTML;

        const widget = container.firstElementChild;

        if (widget) {
            document.body.appendChild(widget);
            initChat();
        }

        return () => {
            document.getElementById('chat-widget')?.remove();
        };
    }, []);

    return null;
};

export default ChatWidget;
