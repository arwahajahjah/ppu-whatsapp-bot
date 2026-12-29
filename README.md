# PPU WhatsApp FAQ bot

## 1. GitHub and Render
1. New GitHub repository; upload all files in this folder.
2. Render > New > Web Service > choose the repository (Free plan).
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn app:app --host 0.0.0.0 --port $PORT`
3. Open your Render URL: it should show `{"status":"ok","faqs":12}`.

## 2a. Meta (as in the video)
1. developers.facebook.com > My Apps > Create app > "Connect with customers through WhatsApp".
2. Step 1 Try it out: copy the Phone Number ID and access token; add your phone as recipient; send Hello World.
3. Render > Environment: `META_PHONE_ID`, `META_TOKEN`, `META_VERIFY_TOKEN` (any secret word you invent).
4. Configuration/webhooks: Callback URL `https://YOUR-APP.onrender.com/meta-webhook`, same verify token,
   Verify and save, then subscribe to `messages`.
5. Tools > Graph API Explorer: token with `whatsapp_business_management` and `whatsapp_business_messaging`,
   then POST `YOUR_WHATSAPP_BUSINESS_ACCOUNT_ID/subscribed_apps`.
6. Send a question to the test number.

The test access token expires (about a day): generate a new one and update `META_TOKEN` before the demo.

## 2b. Twilio (as in the book)
Twilio Console > WhatsApp Sandbox: join with the code shown, set "When a message comes in" to
`https://YOUR-APP.onrender.com/whatsapp-webhook` (POST), then send a question.
