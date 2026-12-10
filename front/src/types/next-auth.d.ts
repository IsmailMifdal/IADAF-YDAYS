import type { DefaultSession } from "next-auth";

declare module "next-auth" {
  interface Session {
    user: {
      /** Primary key from `users.app_users`. */
      id: string;
      /** Language of the account, when one was chosen. */
      lang?: string;
    } & DefaultSession["user"];
  }
}

declare module "next-auth/jwt" {
  interface JWT {
    id?: string;
    lang?: string;
  }
}
