"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.fileEditTool = void 0;
const tool_mock_1 = require("../tool_mock");
const zod_1 = require("zod");
const promises_1 = require("fs/promises");
exports.fileEditTool = (0, tool_mock_1.tool)({
    name: 'file_edit',
    description: 'Apply search-and-replace edits to a file.',
    inputSchema: zod_1.z.object({
        path: zod_1.z.string(),
        edits: zod_1.z.array(zod_1.z.object({
            old_text: zod_1.z.string(),
            new_text: zod_1.z.string()
        }))
    }),
    execute: async ({ path, edits }) => {
        try {
            let content = await (0, promises_1.readFile)(path, 'utf-8');
            for (const edit of edits) {
                if (!content.includes(edit.old_text)) {
                    return `Error: old_text not found exactly in ${path}`;
                }
                content = content.replace(edit.old_text, edit.new_text);
            }
            await (0, promises_1.writeFile)(path, content, 'utf-8');
            return { success: true };
        }
        catch (err) {
            return `Error editing file: ${err.message}`;
        }
    }
});
