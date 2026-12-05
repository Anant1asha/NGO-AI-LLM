"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.fileReadTool = void 0;
const tool_mock_1 = require("../tool_mock");
const zod_1 = require("zod");
const promises_1 = require("fs/promises");
exports.fileReadTool = (0, tool_mock_1.tool)({
    name: 'file_read',
    description: 'Read the contents of a file.',
    inputSchema: zod_1.z.object({
        path: zod_1.z.string().describe('Absolute path to the file')
    }),
    execute: async ({ path }) => {
        try {
            const content = await (0, promises_1.readFile)(path, 'utf-8');
            return content;
        }
        catch (err) {
            return `Error reading file: ${err.message}`;
        }
    }
});
