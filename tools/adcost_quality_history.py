"""Installed into adcost_bot: capture discrepancy episodes in the processing transaction."""
HISTORY_SQL = '''
IF OBJECT_ID('dbo.AdCost_DiscrepancyHistory','U') IS NULL
BEGIN
 CREATE TABLE dbo.AdCost_DiscrepancyHistory (
   EpisodeId BIGINT IDENTITY(1,1) PRIMARY KEY, ChatId BIGINT NOT NULL, MessageId BIGINT NOT NULL,
   FirstSeenAt DATETIME2(0) NOT NULL, LastSeenAt DATETIME2(0) NOT NULL, ResolvedAt DATETIME2(0) NULL,
   Company NVARCHAR(5) NULL, ReportDate NVARCHAR(10) NULL, Supervisor NVARCHAR(100) NULL,
   Errors NVARCHAR(MAX) NULL, ResolutionStatus NVARCHAR(20) NULL, IsBaseline BIT NOT NULL DEFAULT 0
 );
 CREATE UNIQUE INDEX IX_AdCost_DiscrepancyOpen ON dbo.AdCost_DiscrepancyHistory(ChatId,MessageId) WHERE ResolvedAt IS NULL;
 CREATE INDEX IX_AdCost_DiscrepancySeen ON dbo.AdCost_DiscrepancyHistory(FirstSeenAt);
END
'''


def capture(cur, stamp, baseline=False):
    cur.execute(HISTORY_SQL)
    cur.execute('''UPDATE h SET ResolvedAt=?,ResolutionStatus=COALESCE(m.Status,'absent')
      FROM dbo.AdCost_DiscrepancyHistory h LEFT JOIN dbo.AdCost_TelegramMessages m
      ON m.ChatId=h.ChatId AND m.MessageId=h.MessageId
      WHERE h.ResolvedAt IS NULL AND (m.MessageId IS NULL OR m.DeletedAt IS NOT NULL OR m.Status<>'needs_review')''',stamp)
    cur.execute('''UPDATE h SET LastSeenAt=?,Errors=m.Errors,Company=m.Company,ReportDate=m.ReportDate,Supervisor=m.Supervisor
      FROM dbo.AdCost_DiscrepancyHistory h JOIN dbo.AdCost_TelegramMessages m ON m.ChatId=h.ChatId AND m.MessageId=h.MessageId
      WHERE h.ResolvedAt IS NULL AND m.Status='needs_review' AND m.DeletedAt IS NULL''',stamp)
    cur.execute('''INSERT INTO dbo.AdCost_DiscrepancyHistory(ChatId,MessageId,FirstSeenAt,LastSeenAt,Company,ReportDate,Supervisor,Errors,IsBaseline)
      SELECT m.ChatId,m.MessageId,?,?,m.Company,m.ReportDate,m.Supervisor,m.Errors,?
      FROM dbo.AdCost_TelegramMessages m WHERE m.Status='needs_review' AND m.DeletedAt IS NULL
      AND NOT EXISTS(SELECT 1 FROM dbo.AdCost_DiscrepancyHistory h WHERE h.ChatId=m.ChatId AND h.MessageId=m.MessageId AND h.ResolvedAt IS NULL)''',stamp,stamp,baseline)
