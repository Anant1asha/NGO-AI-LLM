"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.ScorecardTUI = void 0;
const chalk_1 = __importDefault(require("chalk"));
const readline_1 = __importDefault(require("readline"));
const child_process_1 = require("child_process");
class ScorecardTUI {
    /**
     * Render the AASHA Pedagogical Scorecard in the terminal and handle educator actions.
     */
    static async show(report, onRepair, onPatch) {
        console.clear();
        this.renderHeader(report);
        this.renderPillars(report);
        this.renderExerciseUtilization(report);
        this.renderDefects(report);
        return new Promise((resolve) => {
            const rl = readline_1.default.createInterface({
                input: process.stdin,
                output: process.stdout
            });
            const promptMenu = () => {
                console.log(chalk_1.default.cyan('\n─────────────────────────────────────────────────────────────'));
                console.log(chalk_1.default.bold('Educator Actions:'));
                if (report.signOffAllowed) {
                    console.log(chalk_1.default.green('  [S] Sign-Off & Publish to Classrooms (Ready!)'));
                }
                else {
                    console.log(chalk_1.default.gray('  [S] Sign-Off & Publish (🔒 Locked — resolve critical violations)'));
                }
                console.log(chalk_1.default.yellow('  [O] Open & Test HTML Build File in Browser (शिक्षक पूर्वावलोकन)'));
                console.log(chalk_1.default.magenta('  [R] Request Targeted Agent Auto-Repair'));
                console.log(chalk_1.default.blue('  [E] Quick Inline Terminal Patch'));
                console.log(chalk_1.default.white('  [V] View Full Details'));
                console.log(chalk_1.default.gray('  [Q] Exit to Batch Queue'));
                console.log(chalk_1.default.cyan('─────────────────────────────────────────────────────────────'));
                rl.question(chalk_1.default.bold('Select action › '), async (ans) => {
                    const choice = ans.trim().toUpperCase();
                    if (choice === 'S') {
                        if (report.signOffAllowed) {
                            console.log(chalk_1.default.green.bold('\n✔ Chapter Signed-Off and Certified for Classroom Deployment!'));
                            rl.close();
                            resolve(true);
                        }
                        else {
                            console.log(chalk_1.default.red('\n✖ Cannot sign-off: Please resolve all critical violations first.'));
                            promptMenu();
                        }
                    }
                    else if (choice === 'O') {
                        console.log(chalk_1.default.cyan(`\nOpening chapter in browser: ${report.htmlPath}...`));
                        this.openInBrowser(report.htmlPath);
                        promptMenu();
                    }
                    else if (choice === 'R') {
                        if (onRepair) {
                            console.log(chalk_1.default.magenta('\nTriggering targeted agent repair...'));
                            rl.close();
                            await onRepair();
                            resolve(false);
                        }
                        else {
                            console.log(chalk_1.default.yellow('Auto-repair handler not configured.'));
                            promptMenu();
                        }
                    }
                    else if (choice === 'E') {
                        if (onPatch) {
                            rl.close();
                            await onPatch();
                            resolve(false);
                        }
                        else {
                            console.log(chalk_1.default.yellow('Inline patch handler not configured.'));
                            promptMenu();
                        }
                    }
                    else if (choice === 'V') {
                        this.renderFullDetails(report);
                        promptMenu();
                    }
                    else if (choice === 'Q') {
                        rl.close();
                        resolve(false);
                    }
                    else {
                        console.log(chalk_1.default.red('Invalid option.'));
                        promptMenu();
                    }
                });
            };
            promptMenu();
        });
    }
    static renderHeader(report) {
        const scoreColor = report.overallScore >= 90 ? chalk_1.default.green.bold : (report.overallScore >= 70 ? chalk_1.default.yellow.bold : chalk_1.default.red.bold);
        console.log(chalk_1.default.bold.cyan('╔═══════════════════════════════════════════════════════════════════╗'));
        console.log(chalk_1.default.bold.cyan('║          AASHA PEDAGOGICAL SCORECARD & READINESS CONSOLE          ║'));
        console.log(chalk_1.default.bold.cyan('╚═══════════════════════════════════════════════════════════════════╝'));
        console.log(`Chapter: ${chalk_1.default.bold.white(report.chapterTitle)}`);
        console.log(`Pedagogical Score: ${scoreColor(report.overallScore + '/100')}  |  Status: ${report.signOffAllowed ? chalk_1.default.green.bold('✔ READY') : chalk_1.default.red.bold('✖ BLOCKED')}`);
        console.log(chalk_1.default.gray(`File: ${report.htmlPath}\n`));
    }
    static renderPillars(report) {
        console.log(chalk_1.default.bold('AASHA Teaching Guide Core Pillars:'));
        const pillars = [
            report.pillars.goldenFlow,
            report.pillars.twoLayerRigor,
            report.pillars.misconceptionsAndHints,
            report.pillars.airGappedSafety
        ];
        for (const p of pillars) {
            const icon = p.passed ? chalk_1.default.green('✔ PASS') : chalk_1.default.red('✖ FAIL');
            const scoreStr = p.score >= 90 ? chalk_1.default.green(`${p.score}%`) : (p.score >= 70 ? chalk_1.default.yellow(`${p.score}%`) : chalk_1.default.red(`${p.score}%`));
            console.log(`  ${icon}  ${p.name.padEnd(46)} [${scoreStr}]`);
        }
    }
    static renderExerciseUtilization(report) {
        const eu = report.exerciseUtilization;
        const icon = eu.passed ? chalk_1.default.green('✔') : chalk_1.default.red('✖');
        console.log(chalk_1.default.bold('\nTextbook Exercise Utilization (100% Curriculum Scope):'));
        console.log(`  ${icon} ${eu.totalAssessed} of ${eu.totalExtracted} textbook exercises converted to 3-tier gamified levels (${chalk_1.default.bold(eu.percentage + '%')})`);
    }
    static renderDefects(report) {
        if (report.criticalViolationsCount > 0) {
            console.log(chalk_1.default.red.bold(`\nCritical Violations (${report.criticalViolationsCount}) — Must be resolved before sign-off:`));
            const allCrit = [
                ...report.pillars.goldenFlow.criticalViolations,
                ...report.pillars.twoLayerRigor.criticalViolations,
                ...report.pillars.misconceptionsAndHints.criticalViolations,
                ...report.pillars.airGappedSafety.criticalViolations
            ];
            for (const cv of allCrit) {
                console.log(chalk_1.default.red(`  • ${cv}`));
            }
        }
        if (report.advisoriesCount > 0) {
            console.log(chalk_1.default.yellow.bold(`\nPedagogical Advisories (${report.advisoriesCount}) — Recommended improvements:`));
            const allAdv = [
                ...report.pillars.goldenFlow.advisories,
                ...report.pillars.twoLayerRigor.advisories,
                ...report.pillars.misconceptionsAndHints.advisories,
                ...report.pillars.airGappedSafety.advisories
            ];
            for (const adv of allAdv) {
                console.log(chalk_1.default.yellow(`  • ${adv}`));
            }
        }
    }
    static renderFullDetails(report) {
        console.log(chalk_1.default.cyan('\n=== Full Pedagogical Audit Details ==='));
        console.log(JSON.stringify(report, null, 2));
    }
    static openInBrowser(filePath) {
        const startCmd = process.platform === 'win32' ? `start "" "${filePath}"` : (process.platform === 'darwin' ? `open "${filePath}"` : `xdg-open "${filePath}"`);
        (0, child_process_1.exec)(startCmd, (err) => {
            if (err) {
                console.error(chalk_1.default.red(`Could not open browser: ${err.message}`));
            }
        });
    }
}
exports.ScorecardTUI = ScorecardTUI;
