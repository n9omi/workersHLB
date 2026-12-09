async function showSurvey() {
  const status = document.getElementById('survey-status');
  try {
    const response = await fetch('./survey.json', {cache:'no-cache'});
    if (!response.ok) throw Error();
    const url = new URL((await response.json()).responderUrl);
    if (url.origin !== 'https://docs.google.com' || !/^\/forms\/d\/(?:e\/)?[\w-]+\/viewform$/.test(url.pathname)) throw Error();
    url.search = '';
    const link = document.getElementById('direct-form');
    link.href = url.href;
    link.hidden = false;
    const frame = document.createElement('iframe');
    frame.title = 'Workers Hotline Bling survey';
    frame.loading = 'lazy';
    url.searchParams.set('embedded','true');
    frame.src = url.href;
    document.getElementById('embed').append(frame);
    status.textContent = 'Complete the survey below or open it directly.';
  } catch { status.textContent = 'The survey is not open yet.'; }
}
showSurvey();
