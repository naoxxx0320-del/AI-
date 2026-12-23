/* トップページの「土俵」：東の質問を押すと、西の見本の答えに切り替わる。外部との通信はしない */
{
const $=s=>document.querySelector(s),q=$('.b-q'),a=$('.b-a'),t=$('.b-t');
const Q=[['温泉旅行を考えて',q.textContent,a.textContent,t.textContent.replace(/^稽古のコツ\s*/,'')],
['入学祝いの手紙',"孫が小学校に入ります。お祝いに添える短い手紙を、下書きしてください。","ご入学おめでとう。\n\nランドセルを背負った姿を、早く見たいです。困ったことがあったら、いつでも電話してね。\n\nもう少しくだけた言い方にもできます。","そのまま写さず、思い出を一つ足すと、ご自分の手紙になります。"],
['大根と鶏肉で一品',"冷蔵庫に大根と鶏肉があります。塩分ひかえめで、何か作れますか？","鶏と大根のやわらか煮はいかがですか。\n\n1　大根を1cmの厚さに切る\n2　鶏肉と一緒に、だしで20分煮る\n3　しょうゆは最後に小さじ2だけ","「2人分で」「柔らかく」と続けて頼むと、作り方を変えてくれます。"],
['あやしいメールが来た',"「荷物を届けられませんでした」とメールが来ました。リンクを押してもいいですか？","押さないでください。\n\n宅配会社のふりをした、にせのメールがよくあります。いつも使っている公式の窓口で確かめましょう。","心配なときは、警察の相談電話 #9110 か、消費者ホットライン 188 へ。人に聞いてよい場面です。"],
['薬を減らしてもいい？',"血圧が下がってきたので、薬を減らしてもいいですか？","それは、私がお答えしてよいことではありません。\n\n自己判断で減らさず、お医者さんか薬剤師さんに聞いてください。","これは禁じ手です。AIが「大丈夫です」と答えてしまうこともあります。お薬のことは、必ず人に確かめます。"]];
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches;let run=0,cur=0;
const show=async i=>{cur=i;const me=++run,[,x,y,z]=Q[i];document.querySelectorAll('#bout-q button').forEach((b,n)=>b.setAttribute('aria-pressed',n===i));
 q.textContent=x;t.hidden=true;const end=()=>{a.textContent=y;const b=document.createElement('b');b.textContent='稽古のコツ';t.replaceChildren(b,'　'+z);t.hidden=false};
 if(calm)return end();for(let n=2;n<y.length;n+=2){a.textContent=y.slice(0,n);await new Promise(r=>setTimeout(r,26));if(me!==run)return}end()};
Q.forEach(([l],i)=>{const li=document.createElement('li'),b=document.createElement('button');b.type='button';b.textContent=l;b.setAttribute('aria-pressed',i===0);b.onclick=()=>show(i);li.append(b);$('#bout-q').append(li)});
$('#bout-next').onclick=()=>show((cur+1)%Q.length)}
