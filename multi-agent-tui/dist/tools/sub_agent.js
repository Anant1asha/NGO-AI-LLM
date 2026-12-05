"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.subAgentTool = void 0;
const tool_mock_1 = require("../tool_mock");
const zod_1 = require("zod");
const agent_1 = require("../agent"); // We'll export runAgent from agent.ts
exports.subAgentTool = (0, tool_mock_1.tool)({
    name: 'sub_agent',
    description: 'Delegate a task to a specialized sub-agent (e.g. Researcher, Coder, Reviewer).',
    inputSchema: zod_1.z.object({
        role: zod_1.z.enum(['Researcher', 'Coder', 'Reviewer']).describe('The persona of the sub-agent'),
        task: zod_1.z.string().describe('The task for the sub-agent to perform')
    }),
    execute: async ({ role, task }) => {
        try {
            console.log(`\n[Orchestrator] Delegating to ${role} sub-agent...`);
            // We will define specific tools based on the role inside agent.ts or here.
            const result = await (0, agent_1.runAgent)(task, role);
            return result;
        }
        catch (err) {
            return `Sub-agent failed: ${err.message}`;
        }
    }
});
