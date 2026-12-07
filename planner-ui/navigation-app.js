// View navigation does not reset calculations, input files or module state.
(()=>{
  const main=document.querySelector('main'),nav=document.getElementById('workspaceNav');
  const views=new Map([
    ['front','Ширина боя, состав групп и доступное снабжение.'],
    ['network','Источники, маршруты, узкие места и сравнение сценариев.'],
    ['map','Импорт карты, выбор провинций, маршруты и сравнение сохранений.'],
    ['help','Ограничения модели и ссылки на справочные материалы.'],
    ['all','Все инструменты на одной странице.']
  ]);
  function select(view,focus=false){
    if(!views.has(view))return;
    main.dataset.view=view;
    for(const button of nav.querySelectorAll('button[data-view]'))button.setAttribute('aria-pressed',String(button.dataset.view===view));
    document.getElementById('workspaceHint').textContent=views.get(view);
    if(focus)nav.querySelector('button[data-view="'+view+'"]').focus();
  }
  nav.addEventListener('click',event=>{const b=event.target.closest('button[data-view]');if(b&&nav.contains(b))select(b.dataset.view);});
  document.getElementById('netOpenFront').addEventListener('click',()=>select('front',true));
  select('front');
})();
