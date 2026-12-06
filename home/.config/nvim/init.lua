--           /\
--          /**\
--         /****\   /\               2chalky
--        /      \ /**\              https://codeberg.org/2chalky
--       /  /\    /    \
--      /  /  \  /      \
--     /  /    \/ /\     \
--    /  /      \/  \/\   \
-- __/__/_______/___/__\___
-- Neovim — Dracula, termguicolors.

-- DTOS never shipped ~/.config/nvim. Kitty/Alacritty were Dracula, so stock
-- nvim looked themed locally. This makes the same colors work over SSH too.
vim.opt.termguicolors = true
vim.opt.background = "dark"
vim.opt.number = true
pcall(vim.cmd.colorscheme, "dracula")
