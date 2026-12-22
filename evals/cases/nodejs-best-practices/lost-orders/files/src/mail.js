export async function sendMail(to, text) {
  await fetch(`${process.env.MAIL_URL}/send`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ to, text }),
  }).catch(() => {});
}
