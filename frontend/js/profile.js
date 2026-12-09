const profileForm = document.getElementById('profile-form');
const pwForm = document.getElementById('password-form');
const alertBox = document.getElementById('alert');
const alertPw = document.getElementById('alert-pw');

(async function init() {
  const me = await renderNav();
  if (!me) { location.href = 'login.html'; return; } // yetkisiz kullanıcıyı girişe yönlendir
  document.getElementById('email').value = me.email;
  document.getElementById('avatar').textContent = (me.fullName || '?').trim().charAt(0).toUpperCase();
  document.getElementById('head-name').textContent = me.fullName || 'Profilim';
  document.getElementById('head-email').textContent = me.email;
  profileForm.fullName.value = me.fullName || '';
  profileForm.phone.value = me.phone || '';
  profileForm.city.value = me.city || '';
  profileForm.bio.value = me.bio || '';
})();

profileForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideAlert(alertBox);
  clearFieldErrors(profileForm);
  const btn = document.getElementById('profile-btn');
  btn.disabled = true;
  try {
    const body = {
      fullName: profileForm.fullName.value,
      phone: profileForm.phone.value,
      city: profileForm.city.value,
      bio: profileForm.bio.value,
    };
    const res = await api('/users/me', { method: 'PUT', body });
    showAlert(alertBox, res.message, 'success');
  } catch (err) {
    if (err.status === 401) return (location.href = 'login.html');
    showFieldErrors(profileForm, err.errors);
    showAlert(alertBox, err.message, 'error');
  } finally { btn.disabled = false; }
});

pwForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideAlert(alertPw);
  clearFieldErrors(pwForm);
  const btn = document.getElementById('pw-btn');
  btn.disabled = true;
  try {
    const body = { currentPassword: pwForm.currentPassword.value, newPassword: pwForm.newPassword.value };
    const res = await api('/users/me/password', { method: 'PUT', body });
    showAlert(alertPw, res.message, 'success');
    pwForm.reset();
  } catch (err) {
    if (err.status === 401) return (location.href = 'login.html');
    showFieldErrors(pwForm, err.errors);
    showAlert(alertPw, err.message, 'error');
  } finally { btn.disabled = false; }
});
