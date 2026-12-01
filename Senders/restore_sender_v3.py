from base64 import b85decode
from hashlib import sha256
from lzma import decompress
from pathlib import Path

payload = """
{Wp48S^xk9=GL@E0stWa761SMbT8$j;8Hah5nTWgXblV}BW9}Pvj{i0q{PKib8SPwS$8|Ryo^0r9>U5Zi2IQVpnnbCsXet6Gtv<l
VFQ!m?$iR~JYeF5YbJ)h!^W9^d&~3_v8!99z2bp_enD`GG>FUsXGGkl``LT=alX+1{<pSSBLHS3LNsn=wPb-dL^o#xv0?vt>Lt^+
j57zoRbse+6pV%}>i`sc$HqhV5cb?$+*Y&p2U_Yk@rA0EP}Rwfw`zqxreyeW3ngmEzn#mz|AuOZ<Du)lb_OXba1}lVKQg*3yjAo6
7yPjNp3r(qr=6{i^cl<?Zz&UVo((AWhe)W;^X?y#%C0&7$m`JV7EO0ni?9rM6C;*Zd!xjDx%1(Ij?%Zz5ze{CvLB(Sy?KZui<OHo
)!5L+EPv@LqAWQFvN<HN*=H%#@Yvri=my)j-?&QhF&#T*dg)DF0O2n*g!jNH!OIw?OMn$A3i+c&_zt{Cy2a8NxO07t6?c=p*2?0t
w{N@nC_0?YC#EqkQQ*rK-vmjhYQFVHfOk6+^}vWU$>}|3AIwz_#fWKQcnH9nn^*Z5S#R4O^=bKtA&*dUFhU;e#{%UgsS=lyOTI7l
$uM*spu?GKWwWGyYaxbfa<lfxil`a-DMTSn5ZB~X{i}V1qgqR_q3#tG=m+KPm$p&M(8&%oqH0G~2RP^Ze1SfBg+#K8m@*>iCp+PM
HFCHOg)v=>VqvsHbEerIG0}gkG-ay$f{41s(GGCW0gko%1mgo(z$%VG7F%W2k7N_t2+IUdez6+(NFU=D$lkiaNb4oQ%c%346a8&H
joqCCBrHhFUCi$J6)nY%->IHW8Erf;bf8(CxN>l11J%#v(wWv>0Sv&{(r1=CU8#5#{rV;vRUupE@C$XpuQfWFx3-yhL`RY$8o6HG
`K-(lb#pp&2D?9c8!%48k!7-Um+@`1_J_6r8T}HtiF^Atqr7EyxSme_>m+GyX1Y!u8U}rr98*8<S>R4yJHzGsX)bE^aeGN?0GND+
zK1t~W(oP3wx`}`e!yfFjaDiAY3GhndIr^q3(UWm6bKuccZl`0k0vpJ9dR7XIe4@x-;0h8h8+x}<66tXg`qGNW$$5>u<OF+{)klJ
KYRjOz#y!*J=L$@4T5@z+0?4>Efmoop*P=MxY~ZmZuq%ucm^b2Uh?xXf{L@+CgV}<@~EDu!lvwvg|wT7r)E2Ny2BJvOO!*szOhT~
(j`q7Zl(+S5#379Iy*kxuCHWIsay`O>}GRm7Ab#T$)tO%#Sa25a{Tj3Cm0tC$UklQff&kdc@_k&E0>mRs=k<p`rysKnb$kA%8NYQ
AHRb04pr4SADp2rR#U-)N4cj$0&k(ozpyV^?z);s#-757K$}MWS{-cE6`tPLnR8=Q(M;Zg)2Tm2vT^+|?uG-gNXAjoY1Quna@gIF
X=B3+0FBkt|1aP8REQ3ta<fen5l;-}9XGsGL&$N{>w?aOHT+^s`m{@=m&-R@BY_3K$o93I>MlX=%^0R%|7dn#gE36XzlhJW(&1?N
dURp~rN>Z*3waIabi97}v-1yIV<NCkUqon@P0qBRQe|nm2_&eo!`14DbfYo5xE==irdu$q-joUAL{biRBSFBLwz{!5_uoLz@e`~k
oq}4QBx<SErVWC?;)YRVRNuq`ip#I$C$C}WJN~`U*+9>%T(-{zL0{clp{+uX?NZ7T#|c3-!+0<AhiaI25jHyrjF<}SXa+YBG6RS<
NT#@bgJ5JVLJZ&ZwEc=cw&Y|=b#d&L2Fw7=)8#m83Bv!bM+0RGHm*p}$-Hd`?TP7~EvP+#KP<eh5E?4`6}n<0#7diC1obr(@&YYj
>q8m5y(yP~ZFvfPpGU;E?{S#hKE~C)O2nF7QYpwy(ljOFP`Vl-5hZ~ls?kokRt6b?&WN+?>KA|Zet}M2=G<a;m<c}eX#XJ^B7?B3
{CBh7kro^$yAq-hc|4R!9FR*H7@c;CydAHfer-!kT}#7Rn|FOiu+|tag^M3YcY9a&wlUTzp6FuXvR{nc%o#Nd7{5^z#z&EAdYt0s
@yafjv7B{)J;)vMZ1>gD9oTKkpj+?R7(8urK3`XM-;XTyo!G*bB8^ljA`=%|^gq4z@o={Z|ETf0D9p1<1!Z&^flhG2ZQJl~0rHwK
Y^~$cLV6^%rqZ5s99aXC-Hai&csN8Wv@O~-XhV&Fk-@2~n);&VS_D~b^wea*Wk7=pjM{FxZ{$s|KzjQ_WoP(w+`)PK!#I(q5|>AA
CaO;Ho;$EE@QoFRJ}paK6|Qgfw^ndCxcui&?jKMj4okzFrsiK3?IyG-M8&skiJ+cbnYJ5O<Ia^j0>6n_oTmv@{+94vM8uR2iF8-B
{R2y9rmq9Qufq=-;smYn!z~o|l%DB)rGYOC9II@zzF<SkxAyMsx#q+K9DI2aSORu9wYm?C5l-?8N_pB{x)txTw3Tql>h;ax-rud(
a4#D_S4iyO=w|;A!FfzhIhkzHd#Hg8ry?+91t&25b~`dMxUh(hr()EUdxcs?DE*gmse1ECo1Xtkgt)S$klVW&y)7$_^4>cx8}!BH
cH|9nOG;z%K(5Ns*6y}mV3~dqb!y4Vsn6J;gmmqw`PH7EF3{@E!xmwmNM8)Pb@`l#yGOywbg&>Z8@eudz#7|Au}rBvcM0xp)R_mZ
%qgploIQ-Ez17IyPr!J1-lAALE1*Uclud$87+=|-gQbP;DP|5h=JIl+{+CF*sVHiQR7Ml4(Ddi@tPlr^;!`y8A9WQ+GpC6MmG~eT
@2R~@a&?T1$c$fb7!7!&r2*S&NWnpe#i-dc2sGdZ5ZnG;!o^2Mqz#|wKKf5zkUnh@f8fnaLswnshrAEFhc8)tfyjZH_d*p_ox0rc
?xpeF0D*Ubd~)Xw+NN0?stPgD$B=7leF6&!_El9X$dIyDIEsM`0Ig;865|G*GQfCI*hQh{Q*&_0?GUw@AsD?`X3^Ro<dCVZ{B%{8
Ph)>d+3dg~!;v};Yq*+ZzLgaAP<OI#f;>ylf_ppe(Y(j6z3jn<Ek<6-A6g(PokQ_TeGXn{YjFvy1mM?!<|s&YCnu<zEk00_VryLl
WmY!*zuKy_VqDbnqXdBqrF&dwAT;n6M)%pG%LLGnOrZi)2WuiQ+Ju7Za*1c)Hc&8QC=p|bX8tRbVMbx_H1bIfjlE&1IFS28tDj5W
nY0FIkZ}|cxdeSnZ&A2Hy*X#a9@EOBN%%m{{$EKlx)g+X9`lhIqTJs#O_Bz&bd5xt@oSOvc!Xlj;zSG`9rysp(KI8a<_I4A7-M?!
IiW{4NrWJUxZWEw6va91W%W@!Z~e_89d&l!3ZP#lhWc3T7A&8sD$Yd=vZi(C8oIHrijhre>z>hiW<SZbxx8mFe#F)V+Dn0-W1=;S
5G9oYG9881#@P2rwQB6TmK*wa*!C?&45q~aJD+8om+rIDJ?c^MB@vG68!Im0d}W^8)+HhdL$w;eC{%7c?S5C+W`e>w5^L&snQ}+)
T(~fZILi+SPgVgPk28r767?m@M#qehLd@`eIa!zFF7qlgbBGsX(0^wEWuP`Yu3ys#PToFVic?4)EcYqP>V4FAFqzyiFAi#pH8qjs
oTzU^ykznWcp&f<{5Uguz?MQZp_KsnY3)L6rns&{jgxwo3`x+sq{9nLly|{q@scAd(2IOff!3)Il6yue&Du$grcBY_{3vJ8J)m6|
*~oC!XgWttxQ8Fw5)tjpJ7HKdA4IR%yd0&i)n;@4Gvo7&I~$`z*k5s-U4v4d-nF8kHmhj4mw6OO^+!;lKim2h&g)kyO9!Ym4jS?5
JC^m5wT~KJ?j0SwJ$>^K!q2UJdZ@?JF*0oS_!k&+=W@AT?n1(qN0%dSUAP7q>Yn}OS(+oj3(_N2TOm;jc0zATO%EZ@B>)!~sEf2r
eYws7<6;Kn;HrlPW-B3!_Uriva!`86>K3Nh=R!<nat5#v>I<DjCR=SNs4RMPB`pu^ZZPX++*+|%!H0&q1y6yl5U)|plgdM*d}`Fy
>mF6IHJ^gwU!~?oL;%{Ki(;ga<U(5&vI3x)uECq7%NmkdRH+<!w}W-J>$D5z!&N_R<5OiBaa-O4V>&GcP?~Y83`gGD@<AB6G>52T
)8P%_#I50-h#=J&TBTgO7^g_9-~XRM?36X2X!l|d|FzwA%0XA-gf70=BFO&B%*<V;PU8!NsNCbWk0Z}z53`S^XEjm_?_WoqU`Ea?
@PCUvjNy+{pLa*N5T!ll;H=W`924*aC;P4n5Y1c)(O||hULxbB7au_)-u3JM>gNx!Q<U)B%L?LOzQD@^z^jk8@d)d;9LROo(+R)`
?|NNO?9tiT2sFlN0DHDh5XSd_;iESt{>aTS{}vm%rb~{BnhlI=x0o&bYj~gw_y{1%+@i%P4~7=T-~;5P3yg)ZP{finCDfm*GkI68
iwy8d&<UxV;gEo>K$sq*hX0co?#-Gt1CSV09pS)M0mLEA<{&F>MvgZrVys0NS*s)=B<2Q>GX}~@I`Ql4_ya>^aEr4KLQJiOTd<>|
*ZedOfxBSkD1M;<vO16t+T=AKPNq_+2%H5KHrZkWk5u+``E=MR`<zuBZ3z*C@FJy&)8W)2?X?JLGDwTa%_YW#lU=7sW*qVs!(r--
5=2uZU;|8|;)&j!C|+Q6*NmcAS=ro&ad_zMb_IjO=oSmGm%l7excCtB_m6#APT!*7Z}&}Pmi`IP|04!4O>UM?{C6w~GK?KO9>=V<
2Oc#;Yy{v;U6;*(A_=fnsuo!6bDxQ3F`5fP`mTDZ-sECA*N2C}p0)&}jvy$9yTze{)NOlWua&Y$z&AvifFu9Nu#ijB>r{izXJ=rn
@+YekSa2N1NSe(OfS!VR!$(uvYN7P;E7>F99)8n0+2RjQO0@4ou)zOvD9?2;ZD(;0w7u$29vHbGH>Xn;3+9Mn4U5*uLnBn<iRzr%
8J9*o>c<Ckch<eLyNH}*zc*vhYR`>Gv`e(>LCh|(HRXj(8>dAbWO6DOT;0*D5)MK<_A?%k$=~>%CjR{h{B*NKNU*$+1{HZbS0U1}
U+f)y;(7JDw`bcj4V_tgpfb^(?gWFg2isAQ)co0b|KXF(R*o0O{WOmV$baTkra!hmi`Tghu0D?*5B6F5vzTAnkrFY>2jZ@>KKtxW
No<@4$KEI=`^gV6<o<Rgh4|PBQ)NqIfR-E9f%-eZu4V?v5Nb^D&tnEnzRUcj?dlD-nA^TdDQp$)z2xJ(ipuTwplt!r8)_+;4uEP4
!9Sr9(r*go0b!2HUFuCe)K4Jo5F5U7ho6tx<SCRn1Ary})^R*-7&%{AOk+b^<NpHm=j`cklaV`%9Q_FbOeCHII*ORG<-@i{vhg}T
Rr0Th0ifJy1TCVd{^&`>iLFy}tO$Jk3dH5pN7lJiKQXb0le_tRDX6Z#4_D;%T3;Jy9al7ESCRu^L8FmwdYd`@UXL%98k$<&rh9HL
q*<KHR&Baub7Dg|^bn<1GRa>s1PsGzYj7qv_vR%*#OQ|I>f}f>GlcDPERaLLgvN@%fZnlcjr9@G)JFT=->tVa_>r=JJty>@XU*os
P0#wdtn1<QrfG@w50t%=AUflFP`~@ZHg-3(8C1BKOli!BIWPRGSvUPP=Z~_EeM0b$-hYQQZQ$>?lR5hVTvOnxl@cZlnXm<Ei-hsh
;oQIW@B1gDLRCIRQiUFYX9b+EN?9ygu1KRD=8K^q7S3Z41_00coGw73TwMoa;!}n&K7GzvTl>}9JPejZmjbMt6>Y#xHRp2V>c%1r
i9}e5ZaXXR)bwY0nxClMQwdQgIRnHNlKQkt<q!H2#a`6IpkPztS=a}T@z})<P@Fk@sTU(CW>kIr=Lk4jf<0U_H9{pvtUmt;Kk?2F
1GlZyJGC6s&Zh)`8&f3rPpi@ljCc(Dq?Cf$q!12CdVVE_hQ8`}?ne__DxDs3?Y@v+IDVa~e_bd83<0=rxMX)AF%EY+G>+d^2gwII
AN8|QhgiG2*7F4@d^!Sk!GQ-`a0(MK=YHfKqvv^*mO)bax(8Dd#BM85bt)Oex!cuUqV@|IIxiGi!@S*yOI4?4RTd%;KwNlk5`(It
Eeji-P4b^`5dcdmdvH=Jj)tlW6Y==a&2`h~Zk&xh>aeP%|4FsrRUjafw`Q2qwJ*Y~!sNHqNI0`R0b=J|`+94=t_~24E~yOK+SLs1
TfgB|CWt}V%$K+iJ;9}y%l#e!y~=i6-vhDsuqSVm@lRcjRC6p!rZvO=9qP3%Z^L@7F+V}8qFT5%y^?`5C6C-}Efs>|_Or084+i;4
{+hji*F%*iYaB#)znsYmPYvcjq@8OR&IY3}6X)Eym&`ZVhSY0Fx!>d+T0Ou8sqY9-fJFIg{1zLO`ix3^uE(?Z=HwYFt`%g&5^X-|
&r#ZAX@aynyQm9LQL1@e6K)l40Y(zG2l=a3&rB95+A8h7l$+zxq1|e8vpOJ#@;n~ON?o|=O}8Unl3bwD7CaO0IT;>1{zd9XD$)~9
{I{|M#~nbUEa-H)EnT{kIFC?{gd}c@q`qH2#H(6u6`N2LeRlP8&TmZL3U#CturZ=K?A5~ugt@pW`~Ouf`&$qEKBtw!(5TwM8GDcf
xrwh`cn6}TEpYnQ!i`91Cw^~QvqqYj<Fz#4B)JB8O@(+eyy2JyQo>Px>9vOC)I6x4Pt&@1@<-k0xY*(vA%`Mp6V(PH4{4=$uJrXW
M|t~n)RP63`^HiWS3{E+?I1$X)rI7RdThrvjkN4b)G32uf1O(p2{JOen;w`ZZpBcot)42(e=-6Yy30b~G6}ByI=@LHi2udBrN-@&
k=xwn2XW$KoX#Kf0>kBr-h7JiSSD^^{~8|vm-J*{WhGU;r^22qvW<RQQSETR$e0bLz{B<rs|qMf9|&*XAP5!x7WT9Dj4y!0N8!h!
tZ`0AAz#BLzYom!chx$7-V!*OU>gqoE#M%5uUv57>UA+bN&kJ+@X?7*lh98-1v_}w3dP@p24F&bYbL=NF4s8Hs=GJ=-g2M(nWVJ3
-sTVSq!w`d2|ujeYPbAR#q1-`(NyZ-D<QG)eK+p-VW`MdM$2|0#<|xtWV@5L?eL$(jZkm<w>(QEU3sGd=2a|UXrh1Gy-VhyS@Jm2
9@mnFc2>&u%f_pr2<bvP9`zv|TccUr71poeOK&1YcjfW5S&SCn6kj$;o?J{}tMjW<(+5fWq1K#eT$lwCA)8)|QXoWX%D3#n|NOC5
VOT!Ddl{6Tw%DYOcaB599&C<lIQUBe-S+atmCkDVbVgUHC8zI8GI2BEEdjP~@^$TiW?k(a!Cre=(|eJ}`j)EwXO}`34EPo?SQBFI
u^Y_~&#N;HU&9fa#*ragJl6-i!w%mMbnjMuY7Hpes~0CFukodR{CpqR8D@-42-WEJiqCJSBcqE0X)L0R)$jMIj3kMvY<x?^A=`^6
45|SsF@?t|)Zg@m!c{k*Q7@5Jmur&+#WK5YM3}DM3STF@;^gpj@+MjKsD(-E-NU^Ex3G(Ia<)=vhTX!WQ4|Tu=T9*()f3q@)%&bH
ifo65-V&H{2KARAUVUG-RY<*sHhEGnvt{?)975Vnp><4XEcXF1%`?X-eiq2quH}LYL+-qrDZ9njyYbwcS;y6}X4{FyW~x|ln-20G
5F&lM0g^C*UI;Z4W*tDOcpXol$_Gk=d$!R%<j-!Bh^$zYI|sKU*oCa76j)L?oI`DmMx;<SPX?agWW;|%F-yitdmqQi>8)K>iHpkv
S9pu;sY`CBo~#&=N;K~)WW?JjG4R(=Z1FJ<^?vD!78|2ekH-PI%%0H1(xuFQ=dv;!A+Ld&1x%HyC^0P%PJz?+zJUt&O2^j+3KF3s
9KSU17D^*OU~OpFvm~5~qL9(@qSD`3qFR4iC{0z9de$C<>r)s}pz#1o2?}m$%_{YqgGA1(5j6L~yhj6kGVp|;r4Lod!hiU1-!`J$
iw}f@cmnbC-K`Vv8fxxFYx%=7kYgH2GjhMbvk&GR00000+43fZdBB5y00FHqwxj_7(7S~=vBYQl0ssI200dcD
"""

data = decompress(b85decode("".join(payload.split())))
expected = "01e464e9875cce604d793c9b12a62730f2949f232a8f0f40f1307598f37fd47d"
if sha256(data).hexdigest() != expected:
    raise SystemExit("File integrity check failed. Copy the entire code block again.")

target = Path(__file__).resolve().with_name("send_message_v3.py")
if target.exists():
    target = target.with_name("send_message_v3.updated.py")

with target.open("xb") as file:
    file.write(data)

print(f"Created {target}")