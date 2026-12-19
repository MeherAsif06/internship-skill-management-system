export function hasActiveAdminSession(token, user) {
  return Boolean(token && user && user.role === "admin");
}

export function resolveRegistrationSession({
  existingToken,
  existingUser,
  newToken,
  newUser,
}) {
  if (hasActiveAdminSession(existingToken, existingUser)) {
    const label = existingUser.full_name
      ? `${existingUser.full_name}`
      : "Admin";
    const studentLabel = newUser?.full_name
      ? `${newUser.full_name} (${newUser.email})`
      : newUser?.email || "the new student";
    return {
      preserveExisting: true,
      token: existingToken,
      user: existingUser,
      message: `Student account created successfully for ${studentLabel}. Your existing admin session (${label}) was preserved.`,
    };
  }

  return {
    preserveExisting: false,
    token: newToken,
    user: newUser,
    message: "",
  };
}
