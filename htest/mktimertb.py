"""timer 的行为测试台：数得对不对、比中了会不会置位、写一清不清得掉、捕获锁不锁得住。

认矩阵：`channels` 决定例化几个通道、比较寄存器有几个；`capture` 两个方向都跑——
开着时给通道一个上升沿，捕获寄存器必须锁住计数值；关掉时同一段动作之后必须读回零。
只测开着的那一半，门控写漏了也看不出来。

原来这一份写死 `capture: True`、通道写死 2，而 `capture` 的默认值是 false——
矩阵每一点跑的都不是那一点。
"""
import json
import pathlib
import sys

out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
out.mkdir(parents=True, exist_ok=True)
cfg = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
label = cfg.get("label", "")
k = cfg.get("knobs", {})
ch = int(k.get("channels", 2))
capture = bool(k.get("capture", False))

NL = chr(10)
# 通道多于一个时才能验「别的通道没被误触发」
cross = "" if ch < 2 else NL.join([
    "      if (x.rdata[1] == 1) begin",
    '        $display("FAIL channel 1 fired without a compare");',
    "        wrong = True;",
    "      end",
])
capt_chk = (
    NL.join([
        "    if (x.rdata == 0) begin",
        '      $display("FAIL capture register still zero after an edge");',
        "      bad <= True;",
        "    end",
    ]) if capture else NL.join([
        "    // 特性关着：同一段动作走完，捕获寄存器必须还是零",
        "    if (x.rdata != 0) begin",
        '      $display("FAIL capture is off yet the register moved: %08h", x.rdata);',
        "      bad <= True;",
        "    end",
    ]))

# 位宽跟着 channels 走，字面量别写死宽度
both_setup = ("      2: cap <= '1;   // 所有通道同一拍一起翻"
              if capture and ch >= 2 else "      2: noAction;")
both_chk = ("\n".join([
    '    if (x.rdata == 0) begin',
    '      $display("FAIL two edges in one cycle: only the lower channel was captured");',
    '      bad <= True;',
    '    end',
]) if capture and ch >= 2 else "    // 只有一路，或者捕获关着，没有同拍可言")

txt = f'''package Timer{label}Tb;

import RegIf::*;
import Timer::*;

// 由 htest/mktimertb.py 生成，勿手改。
// 这一点：channels={ch} capture={capture}

Bit#(8) rCTRL  = 8'h00;
Bit#(8) rPRESC = 8'h04;
Bit#(8) rCNT   = 8'h08;
Bit#(8) rCMP0  = 8'h10;
Bit#(8) rCAPT0 = 8'h30;
Bit#(8) rISTA  = 8'h50;
Bit#(8) rIEN   = 8'h54;

typedef enum {{ Setup, Count, Match, Clear, Past, CheckPast, PastClr,
               Capture, CheckCapt, Both, CheckBoth,
               IdArch, IdCap, IdVer,
               IrqSet, IrqSetChk, IrqClr, IrqClrChk,
               Done }}
  Phase deriving (Bits, Eq);

(* synthesize *)
module mkTimer{label}Tb(Empty);
  TimerIfc#(8, 32, {ch}) t <- mkTimer(TimerCfg {{ capture: {str(capture).title()} }});

  Reg#(Phase)    ph  <- mkReg(Setup);
  Reg#(Bit#(8))  s   <- mkReg(0);
  Reg#(Bit#(32)) cyc <- mkReg(0);
  Reg#(Bool)     bad <- mkReg(False);
  Reg#(Bit#({ch})) cap <- mkReg(0);
  Reg#(Bit#(32)) seenCnt <- mkReg(0);
  // `irq` 走 ista 的端口 0、总线访问走端口 1，**读它的规则不能再碰总线**——
  // 否则 CReg 的两个端口撞在一条规则里，bsc 把那条规则整个丢掉，
  // 表现出来是测试超时而不是报错。所以中断只在这里记一笔，别处只看这一笔。
  Reg#(Bool) sawIrq <- mkReg(False);

  rule pins;
    t.pins.capt(cap);
    if (t.irq) sawIrq <= True;
  endrule

  rule timeout;
    cyc <= cyc + 1;
    if (cyc > 40000) begin
      $display("TIMEOUT in phase %0d", pack(ph));
      $finish(1);
    end
  endrule

  function Action wr(Bit#(8) a, Bit#(32) d) = action
    let _ <- t.regs.access(RegReq {{ addr: a, write: True,
                                    wdata: d, wstrb: 4'hF }});
  endaction;

  rule setup (ph == Setup);
    case (s)
      0: wr(rPRESC, 0);          // 不分频，一拍加一
      1: wr(rCMP0, 20);
      2: wr(rIEN, 32'h1);        // 只开 0 通道
      3: wr(rCTRL, 32'h1);       // en
      default: ph <= Count;
    endcase
    s <= s + 1;
  endrule

  // 数到 10 就看一眼计数器读回来是不是真的在走
  rule counting (ph == Count);
    let x <- t.regs.access(RegReq {{ addr: rCNT, write: False,
                                    wdata: 0, wstrb: 4'hF }});
    if (x.rdata >= 10) begin
      seenCnt <= x.rdata;
      ph <= Match;
    end
  endrule

  // 比中之后中断该拉起来，状态位该置上
  rule matching (ph == Match);
    let x <- t.regs.access(RegReq {{ addr: rISTA, write: False,
                                    wdata: 0, wstrb: 4'hF }});
    Bool wrong = False;
    if (x.rdata[0] == 1) begin
{cross}
      ph <= Clear;
    end
    // 一条规则里只写一次 bad，分支里各写各的会被判成并行冲突
    if (wrong) bad <= True;
  endrule

  rule clearing (ph == Clear);
    wr(rISTA, 32'h1);            // 写一清零
    ph <= Past;
    s  <= 0;
  endrule

  // 设在过去的比较值必须当场响。「读计数、加个差值、写回去」是最常见的用法，
  // 差值算小了或者写晚一格，比较值就落在计数器身后——比较写成正等于的话，
  // 那一次要等 32 位计数器绕满一圈才响，100MHz 下是四十三秒。
  rule pastCmp (ph == Past);
    case (s)
      0: wr(rISTA, 32'h1);       // 先清干净
      1: wr(rCMP0, 5);           // 计数器早过了 20，这个值在它身后
      default: noAction;
    endcase
    if (s > 6) begin ph <= CheckPast; s <= 0; end
    else s <= s + 1;
  endrule

  rule checkPast (ph == CheckPast);
    let x <- t.regs.access(RegReq {{ addr: rISTA, write: False,
                                    wdata: 0, wstrb: 4'hF }});
    if (x.rdata[0] == 0) begin
      $display("FAIL a compare set in the past never fired");
      bad <= True;
    end
    ph <= PastClr;
    s  <= 0;
  endrule

  // 刚才那一响要收拾干净：后面还有一条判据看的是「写一清零」，
  // 起点不干净它就分不出「没清掉」与「清了又响」
  rule pastClr (ph == PastClr);
    wr(rISTA, 32'h1);
    ph <= Capture;
    s  <= 0;
  endrule

  // 通道输入给一个上升沿，计数器该被锁进捕获寄存器
  rule capturing (ph == Capture);
    case (s)
      0: begin
        let x <- t.regs.access(RegReq {{ addr: rISTA, write: False,
                                        wdata: 0, wstrb: 4'hF }});
        if (x.rdata[0] != 0) begin
          $display("FAIL ista not cleared by write one: %08h", x.rdata);
          bad <= True;
        end
      end
      1: cap <= 1;               // 0 通道拉高
      default: ph <= CheckCapt;
    endcase
    s <= s + 1;
  endrule

  rule checkCapt (ph == CheckCapt);
    let x <- t.regs.access(RegReq {{ addr: rCAPT0, write: False,
                                    wdata: 0, wstrb: 4'hF }});
{capt_chk}
    ph <= Both;
    s  <= 0;
  endrule

  // 两路同一拍都来上升沿。按下标写的寄存器接口一拍只锁得住编号最小的那一路，
  // 其余的连个记号都不留——而捕获单元的全部职责就是给外部边沿打时间戳，
  // 两个传感器同拍翻转并不稀奇。
  rule both (ph == Both);
    case (s)
      0: cap <= 0;               // 先落下去，才有得升
{both_setup}
      default: noAction;
    endcase
    if (s > 6) begin ph <= CheckBoth; s <= 0; end
    else s <= s + 1;
  endrule

  rule checkBoth (ph == CheckBoth);
    // 编号最大的那一路：它是最容易被丢掉的
    let x <- t.regs.access(RegReq {{ addr: rCAPT0 + {(ch - 1) * 4}, write: False,
                                    wdata: 0, wstrb: 4'hF }});
{both_chk}
    ph <= IdArch;
  endrule

  rule idArch (ph == IdArch);
    let x <- t.regs.access(RegReq {{ addr: 8'hF4, write: False, wdata: 0, wstrb: 4'hF }});
    if (x.rdata != 32'h0600_0008) begin
      $display("FAIL arch_id=%08h, want 06000008", x.rdata);
      bad <= True;
    end
    ph <= IdCap;
  endrule

  rule idCap (ph == IdCap);
    let x <- t.regs.access(RegReq {{ addr: 8'hF8, write: False, wdata: 0, wstrb: 4'hF }});
    Bit#(8) ch8 = fromInteger({ch});
    Bit#(32) wantCap = {{ ch8, 23'h0, 1'b{"1" if capture else "0"} }};
    if (x.rdata != wantCap) begin
      $display("FAIL cap=%08h, want %08h", x.rdata, wantCap);
      bad <= True;
    end
    ph <= IdVer;
  endrule

  rule idVer (ph == IdVer);
    let x <- t.regs.access(RegReq {{ addr: 8'hFC, write: False, wdata: 0, wstrb: 4'hF }});
    if (x.rdata != 32'h0001_0000) begin
      $display("FAIL version=%08h, want 00010000", x.rdata);
      bad <= True;
    end
    ph <= IrqSet;
  endrule

  rule irqSet (ph == IrqSet);
    wr(8'h58, 32'h1);
    ph <= IrqSetChk;
  endrule

  rule irqSetChk (ph == IrqSetChk);
    if (!t.irq) begin
      $display("FAIL irq_set did not assert irq");
      bad <= True;
    end
    ph <= IrqClr;
  endrule

  rule irqClr (ph == IrqClr);
    wr(8'h5C, 32'h1);
    ph <= IrqClrChk;
  endrule

  rule irqClrChk (ph == IrqClrChk);
    if (t.irq) begin
      $display("FAIL irq_clr did not deassert irq");
      bad <= True;
    end
    ph <= Done;
  endrule

  rule fin (ph == Done);
    if (!sawIrq) begin
      $display("FAIL irq never went high");
      bad <= True;
    end
    if (bad || !sawIrq) $display("FAILED");
    else $display("PASS timer: counts, compares even in the past, clears, captures every channel");
    $finish(bad ? 1 : 0);
  endrule
endmodule

endpackage
'''
(out / f"Timer{label}Tb.bsv").write_text(txt, encoding="utf-8")
print(f"  timer 行为测试台就位：channels={ch} capture={capture}")
