# Implementing AI Agents in Python
## Using frameworks, MCP, and RAG for agentic AI

Repository for Implementing AI Agents in Python hands-on workshop

These instructions will guide you through configuring a GitHub Codespaces environment that you can use to run the course labs. 

<br><br>

**1. Change your codespace's default timeout from 30 minutes to longer.**
To do this, when logged in to GitHub, go to https://github.com/settings/codespaces and scroll down on that page until you see the *Default idle timeout* section. Adjust the value as desired.

<br><br>

![Changing codespace idle timeout value](./images/aa4.png?raw=true "Changing codespace idle timeout value")

<br><br>

**2. Click on the button below to start a new codespace from this repository.**

Click here ➡️  [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/pjgrant/ai-aip?quickstart=1&ref=claude-haiku-switch)

<br><br>

**3. Then click on the option to create a new codespace.**

![Creating new codespace from button](./images/aip1.png?raw=true "Creating new codespace from button")

This will run for several minutes while it gets everything ready.

The codespace may open in Restricted Mode with a banner asking whether you trust the authors
of the files. Click **Trust Folder & Continue**. 

![Trust workspace](./images/ollama48.png?raw=true "Trust workspace")

After the initial startup, it will run a script to setup the python environment, install needed python pieces, install Ollama, and then download the models we will use. This will take several more minutes to run. It will look like this while this is running.

![Final prep](./images/aip2.png?raw=true "Final prep")

The codespace is ready to use when you see a prompt like the one shown below in its terminal.

![Ready to use](./images/aip73.png?raw=true "Ready to use")

<br><br>

**4. Get an API key for Claude (Anthropic) to run Labs 3, 4, 7 and 8.**

The labs use Claude Haiku 5.5 through the Anthropic API. Anthropic's API is paid, not free: you'll need to add billing to your Anthropic account, and the labs use a small amount of it on each run. If you don't set a key, the labs fall back to the local model, which is slower and less reliable for the agent labs.

a. In a browser, go to https://console.anthropic.com and sign in or create an account.

b. Add billing to the account (Settings → Billing), so API calls can run.

c. Go to **API Keys** and click **Create Key**.

d. **Copy the key** right away. You can't view it again later.

<br><br>

**5. Setup your Claude key in your codespace.**

Back in the codespace **TERMINAL**, run the command below to set your key for all terminals. Paste your key when prompted and then hit *Enter*:

```
source scripts/setup-key.sh
```

Afterwards, you should see output that indicates the environment variable ANTHROPIC_API_KEY is set.

To confirm the key works and that the lab models are reachable, run:

```
bash scripts/check-claude.sh
```

You should see `OK claude-haiku-5-5 answers`. If it reports `FAIL`, check that the key was copied correctly and that billing is set up on your Anthropic account.

<br><br>

**6. Run the *warm-up* script for faster LLM interactions.**

This loads the local model into memory and pre-downloads the embedding model Lab 4 needs, so neither download happens in the middle of a lab.

```
python scripts/warmup.py --embed --keep-alive 300m --auto-pull &
```

After this runs, you'll see a **READY FOR WORKSHOP!** message. You can just hit `Enter` to get back to a prompt.
(If you happen to hit an error where the script gets interrupted, just run it again.)

![Run warmup script](./images/aip80.png?raw=true "Run warmup script")

<br><br>

**7. Open up the *labs.md* file so you can follow along with the labs.**
You can either open it in a separate browser instance or open it in the codespace. 

<br><br>

![Opening labs](./images/aip4.png?raw=true "Opening labs")

**Now, you are ready for the labs!**

<br><br>


**NOTE: If your codespace times out and you need to reopen it**

1. Go to https://github.com/your_github_userid/codespaces
2. Find the codespace in the list, right-click, and select *Open in browser*
3. Repeat steps 5 & 6 from the main section above to set the Claude key and run the warmup script again.
<br/><br/>


