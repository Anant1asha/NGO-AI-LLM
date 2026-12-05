"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.shellTool = void 0;
const tool_mock_1 = require("../tool_mock");
const zod_1 = require("zod");
const child_process_1 = require("child_process");
const util_1 = require("util");
const execAsync = (0, util_1.promisify)(child_process_1.exec);
exports.shellTool = (0, tool_mock_1.tool)({
    name: 'shell',
    description: 'Execute shell commands.',
    inputSchema: zod_1.z.object({
        command: zod_1.z.string().describe('Command to run')
    }),
    execute: async ({ command }) => {
        try {
            const { stdout, stderr } = await execAsync(command);
            return { stdout, stderr };
        }
        catch (err) {
            return { error: err.message, stdout: err.stdout, stderr: err.stderr };
        }
    }
});
