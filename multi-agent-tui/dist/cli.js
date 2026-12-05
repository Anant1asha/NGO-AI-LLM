"use strict";
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
const readline_1 = __importDefault(require("readline"));
const chalk_1 = __importDefault(require("chalk"));
const path_1 = __importDefault(require("path"));
const fs_1 = __importDefault(require("fs"));
const dotenv = __importStar(require("dotenv"));
const pedagogical_auditor_1 = require("./pedagogical_auditor");
const scorecard_tui_1 = require("./scorecard_tui");
const pipeline_runner_1 = require("./pipeline_runner");
const remediation_1 = require("./remediation");
dotenv.config();
async function handleAudit(htmlPath) {
    const absPath = path_1.default.resolve(process.cwd(), htmlPath);
    if (!fs_1.default.existsSync(absPath)) {
        console.error(chalk_1.default.red(`Error: HTML file not found at ${absPath}`));
        process.exit(1);
    }
    const intermediatesDir = path_1.default.dirname(absPath);
    let report = pedagogical_auditor_1.PedagogicalAuditor.audit(absPath, intermediatesDir);
    const onPatch = async () => {
        report = await remediation_1.RemediationEngine.quickInlinePatch(report);
        await scorecard_tui_1.ScorecardTUI.show(report, undefined, onPatch);
    };
    await scorecard_tui_1.ScorecardTUI.show(report, undefined, onPatch);
}
async function handleRun(pdfPath, subject, grade) {
    const absPdf = path_1.default.resolve(process.cwd(), pdfPath);
    if (!fs_1.default.existsSync(absPdf)) {
        console.error(chalk_1.default.red(`Error: PDF not found at ${absPdf}`));
        process.exit(1);
    }
    console.log(chalk_1.default.cyan.bold('\n=== AASHA Autonomous Chapter Generation ===\n'));
    const result = await pipeline_runner_1.PipelineRunner.run({
        pdfPath: absPdf,
        subject,
        grade,
        mode: 'full-synthesis'
    });
    if (!result.success) {
        console.error(chalk_1.default.red(`\nPipeline failed: ${result.errorMessage}`));
        process.exit(1);
    }
    console.log(chalk_1.default.green(`\n✔ Generation complete in ${result.durationSeconds.toFixed(1)}s (Cost: $${result.costUsd.toFixed(4)})`));
    console.log(chalk_1.default.cyan('Launching AASHA Pedagogical Scorecard for Educator Audit...\n'));
    await handleAudit(result.htmlPath);
}
function showInteractiveMenu() {
    console.log(chalk_1.default.cyan.bold('\n╔═══════════════════════════════════════════════════════════════════╗'));
    console.log(chalk_1.default.cyan.bold('║       AASHA MULTI-AGENT TUI: EDUCATOR STANDARDS & READINESS       ║'));
    console.log(chalk_1.default.cyan.bold('╚═══════════════════════════════════════════════════════════════════╝'));
    console.log(chalk_1.default.white('1. Audit & Sign-Off Existing Chapter HTML (ऑडिट और शिक्षक सत्यापन)'));
    console.log(chalk_1.default.white('2. Generate New Chapter from School PDF & Audit (किताब से नया चैप्टर)'));
    console.log(chalk_1.default.gray('3. Exit (बाहर निकलें)\n'));
    const rl = readline_1.default.createInterface({
        input: process.stdin,
        output: process.stdout
    });
    rl.question(chalk_1.default.green('Select option (1-3) › '), async (choice) => {
        rl.close();
        if (choice.trim() === '1') {
            const rl2 = readline_1.default.createInterface({ input: process.stdin, output: process.stdout });
            rl2.question(chalk_1.default.cyan('Enter path to chapter.html › '), async (p) => {
                rl2.close();
                if (p.trim())
                    await handleAudit(p.trim());
            });
        }
        else if (choice.trim() === '2') {
            const rl3 = readline_1.default.createInterface({ input: process.stdin, output: process.stdout });
            rl3.question(chalk_1.default.cyan('Enter path to chapter PDF › '), async (pdf) => {
                rl3.question(chalk_1.default.cyan('Enter subject (e.g. math, science) › '), async (subj) => {
                    rl3.question(chalk_1.default.cyan('Enter grade (e.g. 4) › '), async (gr) => {
                        rl3.close();
                        await handleRun(pdf.trim(), subj.trim() || 'math', parseInt(gr.trim() || '4', 10));
                    });
                });
            });
        }
        else {
            console.log(chalk_1.default.gray('Goodbye!'));
        }
    });
}
async function main() {
    const args = process.argv.slice(2);
    if (args.length === 0) {
        showInteractiveMenu();
        return;
    }
    const command = args[0].toLowerCase();
    if (command === 'audit') {
        const htmlPath = args[1];
        if (!htmlPath) {
            console.error(chalk_1.default.red('Usage: npm start -- audit <path-to-chapter.html>'));
            process.exit(1);
        }
        await handleAudit(htmlPath);
    }
    else if (command === 'run') {
        let pdf = '';
        let subject = 'math';
        let grade = 4;
        for (let i = 1; i < args.length; i++) {
            if (args[i] === '--pdf' && args[i + 1])
                pdf = args[++i];
            if (args[i] === '--subject' && args[i + 1])
                subject = args[++i];
            if (args[i] === '--grade' && args[i + 1])
                grade = parseInt(args[++i], 10);
        }
        if (!pdf) {
            console.error(chalk_1.default.red('Usage: npm start -- run --pdf <path.pdf> --subject <subj> --grade <gr>'));
            process.exit(1);
        }
        await handleRun(pdf, subject, grade);
    }
    else {
        showInteractiveMenu();
    }
}
main().catch((err) => {
    console.error(chalk_1.default.red(`Fatal error: ${err.message}`));
    process.exit(1);
});
