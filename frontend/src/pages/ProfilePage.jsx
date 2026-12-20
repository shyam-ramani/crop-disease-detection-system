import { useEffect, useState } from "react";
import { Lock, Save, User } from "lucide-react";
import { useAuth } from "../context/auth-context.js";
import { userService } from "../services/user.service.js";

export function ProfilePage() {
  const { user, setUser } = useAuth();

  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [preferredLanguage, setPreferredLanguage] = useState("en");
  const [location, setLocation] = useState("");
  const [region, setRegion] = useState("");
  const [experienceYears, setExperienceYears] = useState("");
  const [avatarUrl, setAvatarUrl] = useState("");

  const [profileMsg, setProfileMsg] = useState("");
  const [profileErr, setProfileErr] = useState("");
  const [savingProfile, setSavingProfile] = useState(false);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [passwordMsg, setPasswordMsg] = useState("");
  const [passwordErr, setPasswordErr] = useState("");
  const [savingPassword, setSavingPassword] = useState(false);

  useEffect(() => {
    let active = true;
    userService
      .getProfile()
      .then((freshUser) => {
        if (!active) return;
        setUser(freshUser);
        const p = freshUser.profile || {};
        setFullName(p.fullName || "");
        setPhone(p.phone || "");
        setPreferredLanguage(p.preferredLanguage || "en");
        setLocation(p.location || "");
        setRegion(p.region || "");
        setExperienceYears(
          p.experienceYears !== null && p.experienceYears !== undefined
            ? String(p.experienceYears)
            : "",
        );
        setAvatarUrl(p.avatarUrl || "");
      })
      .catch(() => {
        const p = user?.profile || {};
        setFullName(p.fullName || "");
        setPreferredLanguage(p.preferredLanguage || "en");
      });

    return () => {
      active = false;
    };
  }, [setUser, user?.profile]);

  async function handleProfileSubmit(event) {
    event.preventDefault();
    setProfileErr("");
    setProfileMsg("");
    setSavingProfile(true);

    try {
      const payload = {
        fullName: fullName.trim(),
        phone: phone.trim() ? phone.trim() : null,
        preferredLanguage,
        location: location.trim() ? location.trim() : null,
        region: region.trim() ? region.trim() : null,
        experienceYears: experienceYears === "" ? null : Number(experienceYears),
        avatarUrl: avatarUrl.trim() ? avatarUrl.trim() : null,
      };

      const updatedUser = await userService.updateProfile(payload);
      setUser(updatedUser);
      setProfileMsg("Farmer profile updated successfully.");
    } catch (err) {
      const detailMsg = err?.details?.[0]?.message;
      setProfileErr(detailMsg || err?.message || "Failed to update profile.");
    } finally {
      setSavingProfile(false);
    }
  }

  async function handlePasswordSubmit(event) {
    event.preventDefault();
    setPasswordErr("");
    setPasswordMsg("");
    setSavingPassword(true);

    try {
      await userService.changePassword({ currentPassword, newPassword });
      setCurrentPassword("");
      setNewPassword("");
      setPasswordMsg("Password updated successfully. Active refresh sessions were revoked.");
    } catch (err) {
      const detailMsg = err?.details?.[0]?.message;
      setPasswordErr(detailMsg || err?.message || "Failed to update password.");
    } finally {
      setSavingPassword(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Farmer Profile & Account</h1>
          <p className="page-subtitle">
            Signed in as <strong>{user?.email}</strong> ({user?.role || "FARMER"})
          </p>
        </div>
      </div>

      <div className="two-col">
        <div className="card">
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 14 }}>
            <User size={18} color="var(--brand-primary)" />
            <h2 style={{ margin: 0, fontSize: "1.1rem" }}>Personal & Farm Region Details</h2>
          </div>

          {profileErr ? <div className="alert alert-error">{profileErr}</div> : null}
          {profileMsg ? <div className="alert alert-success">{profileMsg}</div> : null}

          <form onSubmit={handleProfileSubmit}>
            <div className="form-group">
              <label className="form-label" htmlFor="prof-name">
                Full Name
              </label>
              <input
                id="prof-name"
                className="form-input"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                minLength={2}
                required
              />
            </div>

            <div className="form-grid">
              <div className="form-group">
                <label className="form-label" htmlFor="prof-phone">
                  Phone Number
                </label>
                <input
                  id="prof-phone"
                  className="form-input"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+91 9876543210"
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="prof-lang">
                  Preferred Language
                </label>
                <select
                  id="prof-lang"
                  className="form-select"
                  value={preferredLanguage}
                  onChange={(e) => setPreferredLanguage(e.target.value)}
                >
                  <option value="en">English (en)</option>
                  <option value="hi">Hindi (hi)</option>
                  <option value="mr">Marathi (mr)</option>
                  <option value="ta">Tamil (ta)</option>
                  <option value="te">Telugu (te)</option>
                  <option value="bn">Bengali (bn)</option>
                </select>
              </div>
            </div>

            <div className="form-grid">
              <div className="form-group">
                <label className="form-label" htmlFor="prof-location">
                  Village / City
                </label>
                <input
                  id="prof-location"
                  className="form-input"
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  placeholder="Pune"
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="prof-region">
                  State / Region
                </label>
                <input
                  id="prof-region"
                  className="form-input"
                  value={region}
                  onChange={(e) => setRegion(e.target.value)}
                  placeholder="Maharashtra"
                />
              </div>
            </div>

            <div className="form-grid">
              <div className="form-group">
                <label className="form-label" htmlFor="prof-exp">
                  Experience (Years)
                </label>
                <input
                  id="prof-exp"
                  type="number"
                  min={0}
                  max={80}
                  className="form-input"
                  value={experienceYears}
                  onChange={(e) => setExperienceYears(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="prof-avatar">
                  Avatar URL (optional)
                </label>
                <input
                  id="prof-avatar"
                  type="url"
                  className="form-input"
                  value={avatarUrl}
                  onChange={(e) => setAvatarUrl(e.target.value)}
                  placeholder="https://..."
                />
              </div>
            </div>

            <button type="submit" className="btn btn-primary" disabled={savingProfile}>
              <Save size={16} />
              <span>{savingProfile ? "Saving..." : "Save Profile"}</span>
            </button>
          </form>
        </div>

        <div className="card">
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 14 }}>
            <Lock size={18} color="var(--brand-primary)" />
            <h2 style={{ margin: 0, fontSize: "1.1rem" }}>Change Password</h2>
          </div>

          {passwordErr ? <div className="alert alert-error">{passwordErr}</div> : null}
          {passwordMsg ? <div className="alert alert-success">{passwordMsg}</div> : null}

          <form onSubmit={handlePasswordSubmit}>
            <div className="form-group">
              <label className="form-label" htmlFor="pw-current">
                Current Password
              </label>
              <input
                id="pw-current"
                type="password"
                className="form-input"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="pw-new">
                New Password
              </label>
              <input
                id="pw-new"
                type="password"
                className="form-input"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                minLength={8}
                placeholder="Min 8 chars, upper, lower & number"
                required
              />
            </div>

            <button type="submit" className="btn btn-secondary" disabled={savingPassword}>
              {savingPassword ? "Updating..." : "Update Password"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
