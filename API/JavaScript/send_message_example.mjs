/** Generic Node.js 18+ example for sending a Darkoob text message. */

function readOptions(argv) {
  const options = {};
  for (let index = 0; index < argv.length; index += 2) {
    const name = argv[index];
    const value = argv[index + 1];
    if (!name?.startsWith("--") || value === undefined) {
      throw new Error(`Invalid argument near: ${name ?? "end of command"}`);
    }
    options[name.slice(2)] = value;
  }
  return options;
}

function buildPayload(kind, recipient, message) {
  if (kind === "group") {
    return { body: message, entity: recipient };
  }

  // `to` is current; `user` supports Darkoob installations using the older name.
  return { body: message, to: recipient, user: recipient };
}

async function main() {
  const options = readOptions(process.argv.slice(2));
  const server = options.server ?? process.env.DARKOOB_SERVER;
  const recipient = options.recipient ?? process.env.DARKOOB_RECIPIENT;
  const kind = options.kind ?? process.env.DARKOOB_RECIPIENT_KIND ?? "user";
  const message = options.message ?? process.env.DARKOOB_MESSAGE;
  const token = process.env.DARKOOB_BOT_TOKEN;

  if (!server || !recipient || !message || !token) {
    throw new Error(
      "server, recipient and message are required; set DARKOOB_BOT_TOKEN for the secret token",
    );
  }
  if (kind !== "user" && kind !== "group") {
    throw new Error("kind must be user or group");
  }

  const response = await fetch(`${server.replace(/\/$/, "")}/SendMessage`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json; charset=utf-8",
      Accept: "application/json",
    },
    body: JSON.stringify(buildPayload(kind, recipient, message)),
    signal: AbortSignal.timeout(30_000),
  });

  const responseBody = (await response.text()).trim();
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${responseBody || response.statusText}`);
  }

  if (!responseBody || responseBody === "OK") {
    console.log(JSON.stringify({ accepted: true, httpStatus: response.status }, null, 2));
    return;
  }

  let responseData;
  try {
    responseData = JSON.parse(responseBody);
  } catch {
    console.log(responseBody);
    return;
  }

  console.log(JSON.stringify(responseData, null, 2));
  if (responseData.results?.some((item) => item.status !== "sent")) {
    process.exitCode = 1;
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
