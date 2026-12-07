-- Paiements Ko-fi
CREATE TABLE "KofiPayment" (
    "id" TEXT NOT NULL,
    "transactionId" TEXT NOT NULL,
    "type" TEXT NOT NULL,
    "amountCents" INTEGER NOT NULL,
    "currency" TEXT NOT NULL,
    "email" TEXT,
    "fromName" TEXT,
    "message" TEXT,
    "tierName" TEXT,
    "days" INTEGER NOT NULL DEFAULT 0,
    "status" TEXT NOT NULL,
    "userId" TEXT,
    "code" TEXT,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "KofiPayment_pkey" PRIMARY KEY ("id")
);

CREATE UNIQUE INDEX "KofiPayment_transactionId_key" ON "KofiPayment"("transactionId");
CREATE INDEX "KofiPayment_createdAt_idx" ON "KofiPayment"("createdAt");

ALTER TABLE "KofiPayment" ADD CONSTRAINT "KofiPayment_userId_fkey" FOREIGN KEY ("userId") REFERENCES "User"("id") ON DELETE SET NULL ON UPDATE CASCADE;
