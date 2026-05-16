# Compliance & Legal Disclaimer

## Read this before running the agent.

### LinkedIn Terms of Service

LinkedIn's [User Agreement](https://www.linkedin.com/legal/user-agreement) explicitly prohibits automated or scripted interaction with the platform:

> *"You agree that you will not: …(8) develop, support or use software, devices, scripts, robots or any other means or processes (including crawlers, browser plugins and add-ons or any other technology) to scrape the Services or otherwise copy profiles and other data from the Services …(9) bypass any access or use restrictions of the Services, such as those related to security or for unauthorized purposes."*

**Running this agent on a real LinkedIn account violates these terms.** Consequences can include:

- Temporary account restrictions ("we've detected unusual activity on your account")
- Permanent account suspension with no appeal
- Loss of your professional network, recommendations, and message history

### How to use this project responsibly

This bundle is intended **for educational purposes only** — teaching agent architecture, web automation, and form-inference patterns. The recommended usage modes are:

1. **A throwaway / test LinkedIn account** that you would not mind losing.
2. **A workshop or classroom environment** where every participant has acknowledged the risk in writing.
3. **Reading the code without running it** to learn the patterns.
4. **Adapting the patterns to platforms where automation is permitted** (your own Greenhouse / Lever / Workday job pipeline; internal job boards; sites that explicitly allow API or RPA use).

### What you should NOT do

- Run the agent on your primary LinkedIn account.
- Submit dozens of applications per day. The rate limit (5/hour) is the **maximum**, not a target. Stay well below.
- Use the agent to spam, scrape data for sale, or harass recruiters.
- Distribute this bundle with the explicit purpose of bypassing LinkedIn's protections.

### Privacy considerations

Your `profile.json` and `your_cv.pdf` contain personal information. The `.gitignore` excludes them from version control by default. **Do not commit them to a public repository.**

If you use the Google Sheets integration, your `service_account.json` is a credential — also excluded from git. Keep it private; if it leaks, rotate the key in Google Cloud Console.

### No warranty

This project is provided "as is", without warranty of any kind. The author and workshop organizer accept no liability for account suspensions, data loss, missed applications, or any other consequences of using this software.

By running the agent, you accept full responsibility for compliance with LinkedIn's terms and applicable law in your jurisdiction.

---

If you are an instructor, please **show this disclaimer on slide 1 of your workshop** and have participants acknowledge it verbally before continuing.
