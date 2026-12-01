// 可选：V5 页面冒烟脚本（需先在 frontend 执行 npm i playwright --no-save，并使用本机 Edge）
// 用法：cd frontend; node ..\deploy\smoke-v5.cjs
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = 'http://127.0.0.1:8090';
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const SHOT_DIR = 'D:\\jju就业平台\\docs\\screenshots-v5';
const PDF = path.join(process.env.TEMP, 'stu001_resume.pdf');

const roles = [
  {
    user: 'stu001',
    home: '/student/home',
    pages: ['/student/home', '/jobs', '/jobs/16', '/student/profile', '/student/favorites', '/student/applications', '/analytics', '/analytics/alumni', '/messages', '/notices', '/profile'],
    shots: ['/student/home', '/student/profile', '/analytics/alumni'],
  },
  {
    user: 'ent001',
    home: '/enterprise/home',
    pages: ['/enterprise/home', '/enterprise/profile', '/enterprise/jobs', '/enterprise/jobs/new', '/enterprise/applications', '/analytics', '/messages', '/notices', '/profile'],
    shots: ['/enterprise/applications'],
  },
  {
    user: 'admin',
    home: '/admin/home',
    pages: ['/admin/home', '/admin/enterprises', '/admin/jobs', '/admin/users', '/admin/invitation-codes', '/admin/notices', '/analytics', '/analytics/alumni', '/messages', '/notices', '/profile'],
    shots: [],
  },
];

async function login(page, user) {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  await page.fill('input[placeholder="请输入登录账号"]', user);
  await page.fill('input[placeholder="请输入密码"]', '123456');
  await page.click('button.submit-btn');
}

(async () => {
  fs.mkdirSync(SHOT_DIR, { recursive: true });
  const browser = await chromium.launch({ headless: true, executablePath: EDGE });
  const report = [];

  for (const role of roles) {
    const context = await browser.newContext({ viewport: { width: 1680, height: 1050 } });
    const page = await context.newPage();
    const errors = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error') errors.push(`console: ${msg.text()}`);
    });
    page.on('pageerror', (err) => errors.push(`pageerror: ${err.message}`));
    page.on('response', (resp) => {
      const url = resp.url();
      if (url.includes('/api/') && resp.status() >= 400) errors.push(`http ${resp.status()} ${url}`);
    });

    await login(page, role.user);
    await page.waitForURL(`**${role.home}`, { timeout: 20000 });
    await page.waitForLoadState('networkidle');

    for (const route of role.pages) {
      const before = errors.length;
      await page.goto(BASE + route, { waitUntil: 'networkidle' });
      await page.waitForTimeout(600);
      const title = await page.title();
      report.push(`${role.user} ${route} -> ${title} | errors=${errors.length - before}`);
      if (role.shots.includes(route)) {
        const name = route.replace(/\//g, '-').replace(/^-/, '');
        await page.screenshot({ path: path.join(SHOT_DIR, `${role.user}${name}.png`), fullPage: true });
      }
    }

    if (role.user === 'stu001' && fs.existsSync(PDF)) {
      await page.goto(BASE + '/student/profile', { waitUntil: 'networkidle' });
      const input = page.locator('input[type=file]');
      if (await input.count()) {
        const before = errors.length;
        await input.first().setInputFiles(PDF);
        await page.waitForTimeout(1500);
        const text = await page.locator('.resume-box').innerText().catch(() => '');
        report.push(`stu001 upload -> ${text.replace(/\n/g, ' / ')} | errors=${errors.length - before}`);
      }
    }

    report.push(`${role.user} total errors=${errors.length}`);
    if (errors.length) report.push(...errors.slice(0, 10).map((e) => `${role.user} ERROR ${e}`));
    await context.close();
  }

  await browser.close();
  console.log(report.join('\n'));
})().catch((err) => {
  console.error('SMOKE FAILED', err);
  process.exit(1);
});

