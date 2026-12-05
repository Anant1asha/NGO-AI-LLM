"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.planTool = void 0;
const tool_mock_1 = require("../tool_mock");
const zod_1 = require("zod");
let currentPlan = '';
exports.planTool = (0, tool_mock_1.tool)({
    name: 'plan',
    description: 'Manage the current plan/todo list.',
    inputSchema: zod_1.z.object({
        action: zod_1.z.enum(['get', 'set', 'append']),
        content: zod_1.z.string().optional()
    }),
    execute: async ({ action, content }) => {
        if (action === 'get')
            return currentPlan;
        if (action === 'set' && content) {
            currentPlan = content;
            return 'Plan updated.';
        }
        if (action === 'append' && content) {
            currentPlan += '\n' + content;
            return 'Plan appended.';
        }
        return 'Invalid action.';
    }
});
