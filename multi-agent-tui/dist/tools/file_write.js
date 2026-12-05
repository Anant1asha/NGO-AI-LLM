"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.fileWriteTool = void 0;
const tool_mock_1 = require("../tool_mock");
const zod_1 = require("zod");
const promises_1 = require("fs/promises");
const path_1 = require("path");
exports.fileWriteTool = (0, tool_mock_1.tool)({
    name: 'file_write',
    description: 'Write content to a file.',
    inputSchema: zod_1.z.object({
        path: zod_1.z.string().describe('Absolute path to the file'),
        content: zod_1.z.string().describe('Content to write')
    }),
    execute: async ({ path, content }) => {
        try {
            await (0, promises_1.mkdir)((0, path_1.dirname)(path), { recursive: true });
            await (0, promises_1.writeFile)(path, content, 'utf-8');
            return { written: true, path };
        }
        catch (err) {
            return `Error writing file: ${err.message}`;
        }
    }
});
