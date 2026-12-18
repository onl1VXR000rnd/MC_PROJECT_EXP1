//+------------------------------------------------------------------+
//| MCLabRecorder.mq5                                                |
//| Recorder pasif untuk Monte Carlo Lab (FINAL 7.17 / 17.28).       |
//| Hanya membaca akun dan posisi lalu menulis snapshot CSV.        |
//| Tidak ada fungsi eksekusi apa pun; tidak meng-include pustaka    |
//| eksekusi order.                                                  |
//+------------------------------------------------------------------+
#property copyright "Monte Carlo Lab"
#property version   "0.2"
#property strict

input int  InpIntervalSec  = 60;     // jeda snapshot (detik, minimum 5)
input bool InpLogPositions = true;   // tulis berkas posisi terbuka juga

const string EQ_HEADER  = "time_server;balance;equity;margin;free_margin;positions";
const string POS_HEADER = "time_server;ticket;symbol;magic;type;volume;price_open;price_current;profit;swap";

string   g_login         = "";
string   g_day_key       = "";
string   g_eq_file       = "";
string   g_pos_file      = "";
datetime g_last_snapshot = 0;

string DayKey(datetime t)
  {
   MqlDateTime dt;
   TimeToStruct(t, dt);
   return StringFormat("%04d%02d%02d", dt.year, dt.month, dt.day);
  }

string EquityFileName(const string day)
  {
   return "mclab_equity_" + g_login + "_" + day + ".csv";
  }

string PositionsFileName(const string day)
  {
   return "mclab_positions_" + g_login + "_" + day + ".csv";
  }

bool EnsureHeader(const string name, const string header)
  {
   int h = FileOpen(name, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE);
   if(h == INVALID_HANDLE)
     {
      Print("MCLabRecorder: gagal membuka ", name, " err=", GetLastError());
      return false;
     }
   if(FileSize(h) == 0)
     {
      FileWriteString(h, header + "\r\n");
      FileFlush(h);
     }
   FileClose(h);
   return true;
  }

bool AppendLine(const string name, const string line)
  {
   int h = FileOpen(name, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE);
   if(h == INVALID_HANDLE)
     {
      Print("MCLabRecorder: gagal menulis ", name, " err=", GetLastError());
      return false;
     }
   FileSeek(h, 0, SEEK_END);
   FileWriteString(h, line + "\r\n");
   FileFlush(h);
   FileClose(h);
   return true;
  }

bool RotateIfNeeded(datetime t)
  {
   string day = DayKey(t);
   if(day == g_day_key && g_eq_file != "" && g_pos_file != "")
      return true;
   g_day_key  = day;
   g_eq_file  = EquityFileName(day);
   g_pos_file = PositionsFileName(day);
   if(!EnsureHeader(g_eq_file, EQ_HEADER))
      return false;
   if(InpLogPositions && !EnsureHeader(g_pos_file, POS_HEADER))
      return false;
   return true;
  }

void RecordSnapshot()
  {
   datetime now = TimeTradeServer();
   if(now <= 0)
      now = TimeCurrent();
   long ts = (long)now;
   long min_interval = (long)MathMax(InpIntervalSec, 5);
   if(g_last_snapshot > 0 && (ts - (long)g_last_snapshot) < min_interval)
      return;
   if(!RotateIfNeeded(now))
      return;

   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   double equity  = AccountInfoDouble(ACCOUNT_EQUITY);
   double margin  = AccountInfoDouble(ACCOUNT_MARGIN);
   double free_m  = AccountInfoDouble(ACCOUNT_MARGIN_FREE);

   string pos_lines[];
   int written = 0;
   if(InpLogPositions)
     {
      int total = PositionsTotal();
      ArrayResize(pos_lines, total);
      for(int i = 0; i < total; i++)
        {
         ulong ticket = PositionGetTicket(i);
         if(ticket == 0)
            continue;
         string symbol = PositionGetString(POSITION_SYMBOL);
         long magic    = PositionGetInteger(POSITION_MAGIC);
         int ptype     = (int)PositionGetInteger(POSITION_TYPE);
         double volume = PositionGetDouble(POSITION_VOLUME);
         double open   = PositionGetDouble(POSITION_PRICE_OPEN);
         double cur    = PositionGetDouble(POSITION_PRICE_CURRENT);
         double profit = PositionGetDouble(POSITION_PROFIT);
         double swap   = PositionGetDouble(POSITION_SWAP);
         pos_lines[written] = StringFormat("%I64d;%I64u;%s;%I64d;%d;%.2f;%.5f;%.5f;%.2f;%.2f",
                                ts, ticket, symbol, magic, ptype, volume,
                                open, cur, profit, swap);
         written++;
        }
     }

   string eq_line = StringFormat("%I64d;%.2f;%.2f;%.2f;%.2f;%d",
                      ts, balance, equity, margin, free_m, written);
   if(!AppendLine(g_eq_file, eq_line))
      return;
   if(InpLogPositions)
     {
      for(int j = 0; j < written; j++)
        {
         if(!AppendLine(g_pos_file, pos_lines[j]))
            break;
        }
     }
   g_last_snapshot = now;
  }

int OnInit()
  {
   g_login = (string)AccountInfoInteger(ACCOUNT_LOGIN);
   if(g_login == "")
     {
      Print("MCLabRecorder: login akun tidak tersedia");
      return INIT_FAILED;
     }
   if(!RotateIfNeeded(TimeCurrent()))
      return INIT_FAILED;
   if(!EventSetTimer((int)MathMax(InpIntervalSec, 5)))
      return INIT_FAILED;
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
  }

void OnTick()
  {
   RecordSnapshot();
  }

void OnTimer()
  {
   RecordSnapshot();
  }
//+------------------------------------------------------------------+
