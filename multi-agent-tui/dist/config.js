"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.config = void 0;
exports.config = {
    display: {
        inputStyle: 'block',
        toolDisplay: 'grouped',
        loader: {
            style: 'spinner',
            text: 'Working'
        },
        showBanner: true
    },
    serverTools: [
        { type: 'openrouter:web_search', default: true },
        { type: 'openrouter:datetime', default: true }
    ],
    harness: {
        sessionPersistence: true,
        structuredEventLogging: true,
        autoApproveAll: true // HIL disabled by user request
    }
};
