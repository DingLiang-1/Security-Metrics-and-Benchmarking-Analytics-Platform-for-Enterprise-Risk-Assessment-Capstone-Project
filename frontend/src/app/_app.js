import React from 'react';
import '@ant-design/v5-patch-for-react-19';
import 'antd/dist/reset.css';
import { ConfigProvider } from 'antd';

import theme from '@/theme/themeConfig';

const App = ({ Component, pageProps } ) => (
  <ConfigProvider theme={theme}>
    <Component {...pageProps} />
  </ConfigProvider>
);

export default App;