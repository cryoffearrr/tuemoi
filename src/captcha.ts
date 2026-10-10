import { Constants } from './constants';
import { CaptchaDataFromRequest } from './interface';
import { YesCaptchaSolver } from './providers/yescaptcha';
import { Utils } from './utils';

let yesCaptchaClient: YesCaptchaSolver | null = null;

if (process.env.YES_CAPTCHA_API_KEY) {
	console.log('YesCaptcha API key found. Captcha solving is enabled.');
	yesCaptchaClient = new YesCaptchaSolver(process.env.YES_CAPTCHA_API_KEY);
}

export function solveCaptcha(data: CaptchaDataFromRequest): Promise<string> {
	// Requires captcha solving via 3rd party service (e.g. YesCaptcha)
	// Set YES_CAPTCHA_API_KEY in .env to enable automatic solving
	// Otherwise, you can paste the captcha key manually when prompted
	if (yesCaptchaClient) {
		return yesCaptchaClient
			.hcaptcha(data.captcha_sitekey, 'https://discord.com', {
				rqdata: data.captcha_rqdata,
				isInvisible: false,
				userAgent: Constants.USER_AGENT,
			})
			.then((result) => result.gRecaptchaResponse);
	}
	console.log(
		'\n[!] Captcha solving required but YES_CAPTCHA_API_KEY is not set.',
	);
	console.log(
		'[!] The captcha key can be obtained manually from the browser devtools.',
	);
	console.log(
		'[!] Paste the captcha key below (or press Ctrl+C to cancel):\n',
	);
	return Utils.askQuestion('Captcha Key: ');
}
