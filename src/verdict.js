/* 郵區判定與候選色點：入口頁與州頁共用同一份實作。

   拆成兩個獨立的問題，不把災後重建當成某個產業的判定值：
     1. 我這一行的一般工作在這裡算不算？（看地區表，逐產業）
     2. 這個郵區有沒有災後重建這條路？（看災害表，獨立於產業）

   候選色點同步用算／不算兩色，災後重建改走 .rt 外環（郵區屬性，不屬於任何
   單一產業）。由 build 注入在主程式之前，兩頁不再各維護一份。 */
var BIT_FIRE = 8, BIT_DISASTER = 16, REBUILD = BIT_FIRE | BIT_DISASTER;
var CAT_COLOR = {work:'var(--c-work)', rebuild:'var(--c-rebuild)', none:'var(--c-none)'};
function hasRecovery(f){ return !!(f & REBUILD); }

function createVerdict(ctx){
  function indGroups(){
    var lang = ctx.getLang();
    var out = [];
    for(var i = 0; i < ctx.industries.length; i++){
      var ind = ctx.industries[i];
      var nm = lang === 'zh' ? ind.label : (ind.label_en || ind.label);
      var g = out.find(function(x){ return x.mask === ind.mask; });
      if(g) g.names.push(nm); else out.push({mask: ind.mask, names: [nm]});
    }
    return out;
  }

  function paintDot(btn, f){
    var g = indGroups();
    var c = function(m){ return (f & m) ? CAT_COLOR.work : CAT_COLOR.none; };
    btn.style.setProperty('--hc', c(g[0].mask));
    btn.style.setProperty('--hc2', c(g[g.length - 1].mask));
    btn.classList.toggle('rt', hasRecovery(f));
  }

  function answerHead(f){
    var T = ctx.T;
    var groups = indGroups().map(function(g){ return {work: !!(f & g.mask)}; });
    var allWork = groups.every(function(g){ return g.work; });
    var noneWork = groups.every(function(g){ return !g.work; });
    if(!allWork && !noneWork) return {say: T('say_depends'), band: 'var(--ink)', none: false};
    if(allWork) return {say: T('say_all_work'), band: CAT_COLOR.work, none: false};
    return hasRecovery(f)
      ? {say: T('say_rebuild_only'), band: CAT_COLOR.rebuild, none: false}
      : {say: T('say_all_none'),     band: CAT_COLOR.none,    none: true};
  }

  function answerBody(f){
    var T = ctx.T, esc = ctx.esc;
    var groups = indGroups().map(function(g){ return {names: g.names, work: !!(f & g.mask)}; });
    var uniform = groups.every(function(g){ return g.work === groups[0].work; });
    var sep = T('p_list_sep');
    var rows = uniform ? '' : groups.map(function(g){
      return '<div class="verdict" style="--vc:' + (g.work ? CAT_COLOR.work : CAT_COLOR.none) + '">'
        + '<span class="dot"></span><span><b>' + esc(T(g.work ? 'grp_work' : 'grp_nowork')) + '</b>'
        + '<br>' + esc(g.names.join(sep)) + '</span></div>';
    }).join('');
    if(!hasRecovery(f)) return rows;
    var when = [(f & BIT_FIRE) ? [T('tbl_bushfire'), T('rec_fire_when')] : null,
                (f & BIT_DISASTER) ? [T('tbl_disaster'), T('rec_disaster_when')] : null]
      .filter(Boolean)
      .map(function(pair){
        return '<p class="rt"><em class="tbl">' + esc(pair[0]) + '</em> ' + esc(pair[1]) + '</p>';
      }).join('');
    return rows
      + '<div class="route"><b>' + esc(T('recovery_h')) + '</b>'
      + '<p><em class="key">' + esc(T('rec_key')) + '</em></p>'
      + when
      + (ctx.aboutUrl
          ? '<p><a class="more" href="' + ctx.aboutUrl + '#recovery">' + esc(T('rec_more')) + '</a></p>'
          : '')
      + '</div>';
  }

  return {indGroups: indGroups, paintDot: paintDot, answerHead: answerHead, answerBody: answerBody};
}
