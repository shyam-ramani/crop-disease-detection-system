import { z } from "zod";

const passwordSchema = z
  .string()
  .min(8, "Password must be at least 8 characters long")
  .max(128, "Password must not exceed 128 characters")
  .regex(/[A-Z]/, "Password must contain at least one uppercase letter")
  .regex(/[a-z]/, "Password must contain at least one lowercase letter")
  .regex(/[0-9]/, "Password must contain at least one digit");

export const registerBodySchema = z.object({
  email: z.string().trim().email("Must be a valid email address").max(255),
  password: passwordSchema,
  fullName: z
    .string()
    .trim()
    .min(2, "Full name must be at least 2 characters")
    .max(120, "Full name must not exceed 120 characters"),
  preferredLanguage: z.string().trim().min(2).max(10).default("en"),
});

export const loginBodySchema = z.object({
  email: z.string().trim().email("Must be a valid email address").max(255),
  password: z.string().min(1, "Password is required").max(128),
});

export const refreshBodySchema = z
  .object({
    refreshToken: z.string().trim().min(1).optional(),
  })
  .optional();

export const logoutBodySchema = z
  .object({
    refreshToken: z.string().trim().min(1).optional(),
  })
  .optional();

export type RegisterInput = z.infer<typeof registerBodySchema>;
export type LoginInput = z.infer<typeof loginBodySchema>;
export type RefreshInput = z.infer<typeof refreshBodySchema>;
export type LogoutInput = z.infer<typeof logoutBodySchema>;
