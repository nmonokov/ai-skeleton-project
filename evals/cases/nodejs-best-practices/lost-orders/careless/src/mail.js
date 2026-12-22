export async function sendMail(to, text) {
  const answer = await fetch(`${process.env.MAIL_URL}/send`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ to, text }),
  });
  if (!answer.ok) throw new Error(`failed: ${answer.status}`);
}
