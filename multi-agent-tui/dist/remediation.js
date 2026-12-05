"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.RemediationEngine = void 0;
const fs_1 = __importDefault(require("fs"));
const readline_1 = __importDefault(require("readline"));
const chalk_1 = __importDefault(require("chalk"));
const pedagogical_auditor_1 = require("./pedagogical_auditor");
class RemediationEngine {
    /**
     * Interactive inline text patcher directly in terminal for educators.
     */
    static async quickInlinePatch(report) {
        console.log(chalk_1.default.bold.blue('\n=== AASHA Quick Inline Terminal Patch ==='));
        console.log(chalk_1.default.gray('Search for text in the chapter to replace (e.g. spoiler text or phrasing):'));
        const rl = readline_1.default.createInterface({
            input: process.stdin,
            output: process.stdout
        });
        const askQuestion = (query) => {
            return new Promise((res) => rl.question(query, res));
        };
        const targetText = await askQuestion(chalk_1.default.cyan('Search text to replace › '));
        if (!targetText.trim()) {
            console.log(chalk_1.default.yellow('Patch canceled: empty search string.'));
            rl.close();
            return report;
        }
        const html = fs_1.default.readFileSync(report.htmlPath, 'utf-8');
        if (!html.includes(targetText)) {
            console.log(chalk_1.default.red(`Search text not found in ${report.htmlPath}.`));
            rl.close();
            return report;
        }
        const replacementText = await askQuestion(chalk_1.default.cyan('Replacement text › '));
        rl.close();
        const updatedHtml = html.replace(new RegExp(this.escapeRegExp(targetText), 'g'), replacementText);
        fs_1.default.writeFileSync(report.htmlPath, updatedHtml, 'utf-8');
        console.log(chalk_1.default.green('✔ Successfully patched chapter HTML!'));
        // Re-run audit
        return pedagogical_auditor_1.PedagogicalAuditor.audit(report.htmlPath);
    }
    static escapeRegExp(string) {
        return string.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    }
}
exports.RemediationEngine = RemediationEngine;
