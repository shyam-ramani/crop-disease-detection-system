import { z } from "zod";

const optionalNullableTrimmedString = (min: number, max: number, label: string) =>
  z
    .union([
      z
        .string()
        .trim()
        .min(min, `${label} must be at least ${min} characters`)
        .max(max, `${label} must not exceed ${max} characters`),
      z.null(),
    ])
    .optional();

export const updateProfileBodySchema = z
  .object({
    fullName: z
      .string()
      .trim()
      .min(2, "Full name must be at least 2 characters")
      .max(120, "Full name must not exceed 120 characters")
      .optional(),
    phone: z
      .union([
        z
          .string()
          .trim()
          .regex(/^\+?[0-9\s()-]{7,20}$/, "Must be a valid phone number"),
        z.null(),
      ])
      .optional(),
    preferredLanguage: z
      .string()
      .trim()
      .regex(/^[a-z]{2}(-[A-Z]{2})?$/, "Must be a valid language code (e.g., en, hi, en-US)")
      .optional(),
    location: optionalNullableTrimmedString(2, 120, "Location"),
    region: optionalNullableTrimmedString(2, 120, "Region"),
    experienceYears: z.union([z.coerce.number().int().min(0).max(80), z.null()]).optional(),
    avatarUrl: z
      .union([
        z
          .string()
          .trim()
          .url("Must be a valid URL")
          .max(500)
          .refine((val) => val.startsWith("https://") || val.startsWith("http://"), {
            message: "Avatar URL must use http:// or https://",
          }),
        z.null(),
      ])
      .optional(),
  })
  .refine((data) => Object.values(data).some((value) => value !== undefined), {
    message: "At least one profile field must be provided for update",
  });

export const changePasswordBodySchema = z
  .object({
    currentPassword: z.string().min(1, "Current password is required").max(128),
    newPassword: z
      .string()
      .min(8, "New password must be at least 8 characters long")
      .max(128, "New password must not exceed 128 characters")
      .regex(/[A-Z]/, "New password must contain at least one uppercase letter")
      .regex(/[a-z]/, "New password must contain at least one lowercase letter")
      .regex(/[0-9]/, "New password must contain at least one digit"),
  })
  .refine((data) => data.currentPassword !== data.newPassword, {
    message: "New password must be different from current password",
    path: ["newPassword"],
  });

export const userIdParamsSchema = z.object({
  id: z.string().uuid("User ID must be a valid UUID"),
});

export type UpdateProfileInput = z.infer<typeof updateProfileBodySchema>;
export type ChangePasswordInput = z.infer<typeof changePasswordBodySchema>;
export type UserIdParams = z.infer<typeof userIdParamsSchema>;
